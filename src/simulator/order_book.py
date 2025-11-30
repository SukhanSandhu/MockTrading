"""
Order Book - Tracks all orders (pending and executed)
"""
from typing import Dict, List, Optional
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import threading


class OrderStatus(Enum):
    """Order status"""
    PENDING = "PENDING"
    PARTIALLY_FILLED = "PARTIALLY_FILLED"
    FILLED = "FILLED"
    CANCELLED = "CANCELLED"
    REJECTED = "REJECTED"


class OrderSide(Enum):
    """Order side"""
    BUY = "BUY"
    SELL = "SELL"


@dataclass
class Order:
    """Order data structure"""
    order_id: str
    strategy_id: str
    symbol: str
    side: OrderSide
    quantity: int
    price: float
    order_type: str = "LIMIT"  # LIMIT, MARKET
    status: OrderStatus = OrderStatus.PENDING
    filled_quantity: int = 0
    average_price: float = 0.0
    timestamp: datetime = field(default_factory=datetime.now)
    stop_loss: Optional[float] = None
    target: Optional[float] = None


class OrderBook:
    """
    Shared order book with strategy ownership tracking
    """
    
    def __init__(self):
        self._orders: Dict[str, Order] = {}
        self._strategy_orders: Dict[str, List[str]] = {}  # strategy_id -> [order_ids]
        self._lock = threading.RLock()
        self._order_counter = 0
    
    def generate_order_id(self) -> str:
        """Generate unique order ID"""
        with self._lock:
            self._order_counter += 1
            return f"ORD_{self._order_counter:08d}"
    
    def add_order(self, order: Order) -> str:
        """
        Add order to book
        
        Args:
            order: Order to add
            
        Returns:
            order_id: Generated order ID
        """
        with self._lock:
            if not order.order_id:
                order.order_id = self.generate_order_id()
            
            self._orders[order.order_id] = order
            
            if order.strategy_id not in self._strategy_orders:
                self._strategy_orders[order.strategy_id] = []
            self._strategy_orders[order.strategy_id].append(order.order_id)
            
            return order.order_id
    
    def get_order(self, order_id: str) -> Optional[Order]:
        """Get order by ID"""
        with self._lock:
            return self._orders.get(order_id)
    
    def update_order(self, order_id: str, **kwargs):
        """
        Update order fields
        
        Args:
            order_id: Order ID to update
            **kwargs: Fields to update
        """
        with self._lock:
            if order_id in self._orders:
                order = self._orders[order_id]
                for key, value in kwargs.items():
                    if hasattr(order, key):
                        setattr(order, key, value)
    
    def get_orders_by_strategy(self, strategy_id: str) -> List[Order]:
        """Get all orders for a strategy"""
        with self._lock:
            order_ids = self._strategy_orders.get(strategy_id, [])
            return [self._orders[oid] for oid in order_ids if oid in self._orders]
    
    def get_pending_orders(self) -> List[Order]:
        """Get all pending orders"""
        with self._lock:
            return [order for order in self._orders.values() 
                   if order.status in [OrderStatus.PENDING, OrderStatus.PARTIALLY_FILLED]]
    
    def get_all_orders(self) -> List[Order]:
        """Get all orders"""
        with self._lock:
            return list(self._orders.values())
    
    def cancel_order(self, order_id: str) -> bool:
        """Cancel an order"""
        with self._lock:
            if order_id in self._orders:
                order = self._orders[order_id]
                if order.status in [OrderStatus.PENDING, OrderStatus.PARTIALLY_FILLED]:
                    order.status = OrderStatus.CANCELLED
                    return True
            return False
    
    def cancel_strategy_orders(self, strategy_id: str) -> int:
        """Cancel all pending orders for a strategy"""
        with self._lock:
            order_ids = self._strategy_orders.get(strategy_id, [])
            cancelled = 0
            for order_id in order_ids:
                if self.cancel_order(order_id):
                    cancelled += 1
            return cancelled

