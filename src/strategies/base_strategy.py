"""
Base Strategy - Abstract base class for all strategies
"""
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from datetime import datetime
from ..simulator import XTSSimulator
from ..core.event_bus import EventBus, Event, EventType


class BaseStrategy(ABC):
    """
    Abstract base class for trading strategies
    """
    
    def __init__(self, strategy_id: str, simulator: XTSSimulator, event_bus: EventBus,
                 alert_service=None):
        """
        Initialize strategy
        
        Args:
            strategy_id: Unique strategy identifier
            simulator: XTS Simulator instance
            event_bus: Event bus for subscribing to events
            alert_service: Optional alert service for trade notifications
        """
        self.strategy_id = strategy_id
        self.simulator = simulator
        self.event_bus = event_bus
        self.alert_service = alert_service
        self.status = "STOPPED"  # STOPPED, RUNNING, PAUSED
        self.subscribed_events = []
        self.start_time: Optional[datetime] = None
        self.stop_time: Optional[datetime] = None
    
    def start(self):
        """Start the strategy"""
        if self.status == "RUNNING":
            return
        
        self.status = "RUNNING"
        self.start_time = datetime.now()
        self._subscribe_to_events()
        
        # Publish strategy started event
        self.event_bus.publish_event(
            EventType.STRATEGY_STARTED,
            {"strategy_id": self.strategy_id}
        )
    
    def stop(self):
        """Stop the strategy"""
        if self.status == "STOPPED":
            return
        
        self.status = "STOPPED"
        self.stop_time = datetime.now()
        self._unsubscribe_from_events()
        
        # Square off all positions
        self.simulator.square_off_all(self.strategy_id)
        
        # Publish strategy stopped event
        self.event_bus.publish_event(
            EventType.STRATEGY_STOPPED,
            {"strategy_id": self.strategy_id}
        )
    
    def _subscribe_to_events(self):
        """Subscribe to required events (non-MARKET_TICK events)"""
        # Subscribe to event types (except MARKET_TICK which is handled by StrategyManager)
        for event_type in self.get_subscribed_event_types():
            if event_type != EventType.MARKET_TICK:
                # For non-MARKET_TICK events, subscribe normally
                self.event_bus.subscribe(event_type, self._on_event)
                self.subscribed_events.append((event_type, self._on_event))
        # Note: MARKET_TICK subscriptions are handled by StrategyManager based on get_required_symbols()
    
    def _unsubscribe_from_events(self):
        """Unsubscribe from events"""
        # Unsubscribe from general events (MARKET_TICK is handled by StrategyManager)
        for event_type, callback in self.subscribed_events:
            self.event_bus.unsubscribe(event_type, callback)
        self.subscribed_events.clear()
        # Note: Symbol subscriptions are cleaned up by StrategyManager
    
    def _on_event(self, event: Event):
        """Internal event handler - routes to strategy-specific handler"""
        if self.status != "RUNNING":
            return
        
        try:
            # Log event reception if logger available
            if hasattr(self, 'logger') and self.logger:
                self.logger.debug(f"Processing event: {event.event_type.value}")
            self.on_event(event)
        except Exception as e:
            error_msg = f"Error in strategy {self.strategy_id} event handler: {e}"
            print(error_msg)
            if hasattr(self, 'logger') and self.logger:
                self.logger.error(error_msg)
    
    @abstractmethod
    def get_subscribed_event_types(self) -> list:
        """Return list of event types this strategy subscribes to"""
        pass
    
    def get_required_symbols(self) -> list:
        """
        Return list of symbols this strategy needs to receive market ticks for.
        Override this method to specify symbol subscriptions.
        Returns empty list to subscribe to all symbols (backward compatibility).
        
        Returns:
            List of symbol strings (e.g., ["NIFTY"]) or empty list for all symbols
        """
        return []
    
    @abstractmethod
    def on_event(self, event: Event):
        """Handle incoming event"""
        pass
    
    def place_order(self, symbol: str, side: str, quantity: int, price: float,
                   order_type: str = "LIMIT", stop_loss: Optional[float] = None,
                   target: Optional[float] = None) -> str:
        """
        Place an order
        
        Args:
            symbol: Symbol
            side: "BUY" or "SELL"
            quantity: Quantity
            price: Price
            order_type: "LIMIT" or "MARKET"
            stop_loss: Optional stop loss
            target: Optional target
            
        Returns:
            order_id
        """
        from ..simulator import OrderSide
        order_side = OrderSide.BUY if side.upper() == "BUY" else OrderSide.SELL
        order_id = self.simulator.place_order(
            self.strategy_id, symbol, order_side, quantity, price,
            order_type, stop_loss, target
        )
        
        # Send alert for order placed
        if self.alert_service:
            self.alert_service.send_trade_alert(
                alert_type="ORDER_PLACED",
                strategy_id=self.strategy_id,
                symbol=symbol,
                side=side,
                quantity=quantity,
                price=price,
                order_id=order_id,
                additional_info=f"Type: {order_type}"
            )
        
        return order_id
    
    def get_positions(self):
        """Get strategy positions"""
        return self.simulator.get_positions(self.strategy_id)
    
    def get_pnl(self) -> float:
        """Get total PnL for strategy"""
        return self.simulator.position_manager.calculate_total_pnl(self.strategy_id)

