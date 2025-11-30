"""
XTS Simulator - Mocks XTS Symphony API
"""
from typing import Dict, List, Optional, Any
from datetime import datetime
import threading
from .order_book import OrderBook, Order, OrderSide, OrderStatus
from .position_manager import PositionManager, Position
from ..core.event_bus import EventBus, EventType


class XTSSimulator:
    """
    Simulator that mocks XTS Symphony API
    """
    
    def __init__(self, event_bus: EventBus, slippage_bps: float = 5.0, orders_dir: str = "logs/orders"):
        """
        Initialize simulator
        
        Args:
            event_bus: Event bus for publishing events
            slippage_bps: Slippage in basis points (default 5 bps = 0.05%)
            orders_dir: Directory for order logs
        """
        self.event_bus = event_bus
        self.slippage_bps = slippage_bps
        self.orders_dir = orders_dir
        self.order_book = OrderBook()
        self.position_manager = PositionManager()
        self._market_data: Dict[str, float] = {}  # symbol -> current price
        self._first_tick_received: Dict[str, bool] = {}  # symbol -> bool (if first tick received)
        self._lock = threading.RLock()
        
        # Initialize order logging (lazy import to avoid circular dependency)
        self.order_logger = None
        self.logging_handler = None
        self.orders_dir = orders_dir
        self._setup_order_logging()
    
    def _setup_order_logging(self):
        """Setup order logging (called after initialization to avoid circular imports)"""
        try:
            from ..tasks.order_logger import OrderLogger, OrderLoggingHandler
            self.order_logger = OrderLogger(self.orders_dir)
            self.logging_handler = OrderLoggingHandler(self.order_logger, self.order_book)
            
            # Subscribe to order events
            self.event_bus.subscribe(EventType.ORDER_PLACED, self.logging_handler.handle_order_placed)
            self.event_bus.subscribe(EventType.ORDER_FILLED, self.logging_handler.handle_order_filled)
        except ImportError:
            # If order logger not available, continue without it
            pass
    
    def update_market_data(self, symbol: str, price: float):
        """
        Update market data
        
        Args:
            symbol: Symbol
            price: Current price
        """
        with self._lock:
            self._market_data[symbol] = price
            self._first_tick_received[symbol] = True  # Mark that we've received at least one tick
            self.position_manager.update_price(symbol, price)
    
    def get_market_data(self, symbol: str) -> Optional[float]:
        """
        Get current market price
        
        Args:
            symbol: Symbol
            
        Returns:
            Current price or None
        """
        with self._lock:
            return self._market_data.get(symbol)
    
    def has_received_first_tick(self, symbol: str) -> bool:
        """
        Check if first market tick has been received for a symbol
        
        Args:
            symbol: Symbol to check
            
        Returns:
            True if at least one tick has been received, False otherwise
        """
        with self._lock:
            return self._first_tick_received.get(symbol, False)
    
    def place_order(self, strategy_id: str, symbol: str, side: OrderSide, 
                   quantity: int, price: float, order_type: str = "LIMIT",
                   stop_loss: Optional[float] = None, target: Optional[float] = None) -> str:
        """
        Place an order (mocked)
        
        Args:
            strategy_id: Strategy ID
            symbol: Symbol
            side: BUY or SELL
            quantity: Quantity
            price: Limit price
            order_type: LIMIT or MARKET
            stop_loss: Stop loss price
            target: Target price
            
        Returns:
            order_id: Generated order ID
        """
        order = Order(
            order_id="",
            strategy_id=strategy_id,
            symbol=symbol,
            side=side,
            quantity=quantity,
            price=price,
            order_type=order_type,
            stop_loss=stop_loss,
            target=target
        )
        
        order_id = self.order_book.add_order(order)
        
        # Publish order placed event
        self.event_bus.publish_event(
            EventType.ORDER_PLACED,
            {
                "order_id": order_id,
                "strategy_id": strategy_id,
                "symbol": symbol,
                "side": side.value,
                "quantity": quantity,
                "price": price
            }
        )
        
        return order_id
    
    def get_positions(self, strategy_id: Optional[str] = None) -> List[Position]:
        """
        Get positions
        
        Args:
            strategy_id: Optional strategy ID filter
            
        Returns:
            List of positions
        """
        if strategy_id:
            return self.position_manager.get_strategy_positions(strategy_id)
        return self.position_manager.get_all_positions()
    
    def square_off_all(self, strategy_id: Optional[str] = None) -> int:
        """
        Square off all positions
        
        Args:
            strategy_id: Optional strategy ID filter
            
        Returns:
            Number of positions closed
        """
        if strategy_id:
            positions = self.position_manager.get_strategy_positions(strategy_id)
            for pos in positions:
                current_price = self.get_market_data(pos.symbol) or pos.current_price
                self._close_position(pos, current_price)
            return len(positions)
        else:
            positions = self.position_manager.get_all_positions()
            for pos in positions:
                current_price = self.get_market_data(pos.symbol) or pos.current_price
                self._close_position(pos, current_price)
            return len(positions)
    
    def _close_position(self, position: Position, current_price: float):
        """Helper to close a position"""
        # Calculate realized PnL
        realized_pnl = (current_price - position.average_price) * position.quantity
        
        # Update position with realized PnL before closing
        position.realized_pnl += realized_pnl
        position.current_price = current_price
        
        # Close position
        self.position_manager.close_position(position.strategy_id, position.symbol)
    
    def execute_order(self, order_id: str, execution_price: Optional[float] = None) -> bool:
        """
        Execute an order (called by order execution thread)
        
        Args:
            order_id: Order ID
            execution_price: Optional execution price (if None, uses order price with slippage)
            
        Returns:
            True if executed, False otherwise
        """
        order = self.order_book.get_order(order_id)
        if not order or order.status not in [OrderStatus.PENDING, OrderStatus.PARTIALLY_FILLED]:
            return False
        
        current_price = self.get_market_data(order.symbol)
        if not current_price:
            current_price = order.price
        
        # Apply slippage
        if execution_price is None:
            slippage = (self.slippage_bps / 10000) * current_price
            if order.side == OrderSide.BUY:
                execution_price = current_price + slippage
            else:
                execution_price = current_price - slippage
        
        # Update order
        order.filled_quantity = order.quantity
        order.average_price = execution_price
        order.status = OrderStatus.FILLED
        
        # Update position
        quantity = order.quantity if order.side == OrderSide.BUY else -order.quantity
        self.position_manager.update_position(
            order.strategy_id,
            order.symbol,
            quantity,
            execution_price,
            current_price
        )
        
        # Publish order filled event
        self.event_bus.publish_event(
            EventType.ORDER_FILLED,
            {
                "order_id": order_id,
                "strategy_id": order.strategy_id,
                "symbol": order.symbol,
                "side": order.side.value,
                "quantity": order.quantity,
                "price": execution_price
            }
        )
        
        return True

