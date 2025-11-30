"""
Event Bus - Pub/Sub pattern for event-driven architecture
"""
from typing import Dict, List, Callable, Any
from enum import Enum
import threading
from dataclasses import dataclass
from datetime import datetime


class EventType(Enum):
    """Event types in the system"""
    MARKET_TICK = "MARKET_TICK"
    MARKET_CANDLE = "MARKET_CANDLE"
    TIMER_EVENT = "TIMER_EVENT"
    USER_COMMAND = "USER_COMMAND"
    ORDER_FILLED = "ORDER_FILLED"
    ORDER_PLACED = "ORDER_PLACED"
    POSITION_UPDATE = "POSITION_UPDATE"
    STRATEGY_STARTED = "STRATEGY_STARTED"
    STRATEGY_STOPPED = "STRATEGY_STOPPED"


@dataclass
class Event:
    """Event data structure"""
    event_type: EventType
    data: Dict[str, Any]
    timestamp: datetime = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now()


class EventBus:
    """
    Pub/Sub Event Bus for decoupled event communication
    """
    
    def __init__(self):
        self._subscribers: Dict[EventType, List[Callable]] = {}
        # Symbol-specific subscriptions: {EventType: {symbol: [callbacks]}}
        self._symbol_subscribers: Dict[EventType, Dict[str, List[Callable]]] = {}
        self._lock = threading.RLock()
    
    def subscribe(self, event_type: EventType, callback: Callable[[Event], None]):
        """
        Subscribe to an event type
        
        Args:
            event_type: Type of event to subscribe to
            callback: Function to call when event is published
        """
        with self._lock:
            if event_type not in self._subscribers:
                self._subscribers[event_type] = []
            self._subscribers[event_type].append(callback)
    
    def unsubscribe(self, event_type: EventType, callback: Callable[[Event], None]):
        """
        Unsubscribe from an event type
        
        Args:
            event_type: Type of event to unsubscribe from
            callback: Function to remove from subscribers
        """
        with self._lock:
            if event_type in self._subscribers:
                try:
                    self._subscribers[event_type].remove(callback)
                except ValueError:
                    pass
    
    def subscribe_to_symbol(self, event_type: EventType, symbol: str, callback: Callable[[Event], None]):
        """
        Subscribe to an event type for a specific symbol
        
        Args:
            event_type: Type of event to subscribe to (typically MARKET_TICK)
            symbol: Symbol to subscribe to (e.g., "NIFTY")
            callback: Function to call when event is published for this symbol
        """
        with self._lock:
            if event_type not in self._symbol_subscribers:
                self._symbol_subscribers[event_type] = {}
            if symbol not in self._symbol_subscribers[event_type]:
                self._symbol_subscribers[event_type][symbol] = []
            if callback not in self._symbol_subscribers[event_type][symbol]:
                self._symbol_subscribers[event_type][symbol].append(callback)
    
    def unsubscribe_from_symbol(self, event_type: EventType, symbol: str, callback: Callable[[Event], None]):
        """
        Unsubscribe from an event type for a specific symbol
        
        Args:
            event_type: Type of event to unsubscribe from
            symbol: Symbol to unsubscribe from
            callback: Function to remove from subscribers
        """
        with self._lock:
            if event_type in self._symbol_subscribers:
                if symbol in self._symbol_subscribers[event_type]:
                    try:
                        self._symbol_subscribers[event_type][symbol].remove(callback)
                    except ValueError:
                        pass
    
    def publish(self, event: Event):
        """
        Publish an event to all subscribers
        
        For MARKET_TICK events, also checks symbol-specific subscriptions.
        
        Args:
            event: Event to publish
        """
        callbacks_to_invoke = []
        
        with self._lock:
            # For MARKET_TICK events, ONLY use symbol-specific subscriptions (no general subscribers)
            # This ensures strategies only receive ticks for their subscribed symbols
            if event.event_type == EventType.MARKET_TICK:
                symbol = event.data.get('symbol')
                if symbol:
                    symbol_subscribers = self._symbol_subscribers.get(event.event_type, {})
                    # Check exact symbol match only (no prefix matching)
                    if symbol in symbol_subscribers:
                        callbacks_to_invoke.extend(symbol_subscribers[symbol])
            else:
                # For other event types, use general subscribers
                general_subscribers = self._subscribers.get(event.event_type, [])
                callbacks_to_invoke.extend(general_subscribers)
        
        # Call subscribers outside lock to avoid deadlocks
        for callback in callbacks_to_invoke:
            try:
                callback(event)
            except Exception as e:
                print(f"Error in event subscriber: {e}")
    
    def publish_event(self, event_type: EventType, data: Dict[str, Any]):
        """
        Convenience method to create and publish an event
        
        Args:
            event_type: Type of event
            data: Event data
        """
        event = Event(event_type=event_type, data=data)
        self.publish(event)
    
    def get_subscriber_count(self, event_type: EventType) -> int:
        """Get number of subscribers for an event type"""
        with self._lock:
            return len(self._subscribers.get(event_type, []))

