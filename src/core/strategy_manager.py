"""
Strategy Manager - Manages strategies with thread pool
"""
from typing import Dict, Optional
from concurrent.futures import ThreadPoolExecutor, Future
import threading
from ..strategies.base_strategy import BaseStrategy
from ..core.event_bus import EventBus, Event, EventType


class StrategyManager:
    """
    Manages strategies with thread pool for event-driven execution
    """
    
    def __init__(self, event_bus: EventBus, pool_size: int = 10):
        """
        Initialize strategy manager
        
        Args:
            event_bus: Event bus instance
            pool_size: Size of thread pool for strategies
        """
        self.event_bus = event_bus
        self.pool_size = pool_size
        self.strategies: Dict[str, BaseStrategy] = {}
        self.executor = ThreadPoolExecutor(max_workers=pool_size, thread_name_prefix="Strategy")
        self._lock = threading.RLock()
        # Track symbol subscriptions: {symbol: set of strategy_ids}
        self._symbol_subscriptions: Dict[str, set] = {}
        
        # Subscribe to events that trigger strategy execution
        # MARKET_TICK is handled via symbol-specific subscriptions in start_strategy()
        self.event_bus.subscribe(EventType.MARKET_CANDLE, self._on_market_candle)
        self.event_bus.subscribe(EventType.TIMER_EVENT, self._on_timer_event)
        self.event_bus.subscribe(EventType.USER_COMMAND, self._on_user_command)
    
    def register_strategy(self, strategy: BaseStrategy):
        """
        Register a strategy
        
        Args:
            strategy: Strategy instance
        """
        with self._lock:
            self.strategies[strategy.strategy_id] = strategy
            print(f"Strategy registered: {strategy.strategy_id}")
    
    def unregister_strategy(self, strategy_id: str):
        """
        Unregister a strategy
        
        Args:
            strategy_id: Strategy ID
        """
        with self._lock:
            if strategy_id in self.strategies:
                strategy = self.strategies[strategy_id]
                strategy.stop()
                del self.strategies[strategy_id]
                print(f"Strategy unregistered: {strategy_id}")
    
    def start_strategy(self, strategy_id: str) -> bool:
        """
        Start a strategy and subscribe to its required symbols
        
        Args:
            strategy_id: Strategy ID
            
        Returns:
            True if started, False otherwise
        """
        with self._lock:
            strategy = self.strategies.get(strategy_id)
            if strategy:
                strategy.start()
                
                # Subscribe to required symbols for MARKET_TICK events
                required_symbols = strategy.get_required_symbols()
                if required_symbols:
                    for symbol in required_symbols:
                        # Subscribe to symbol via EventBus
                        self.event_bus.subscribe_to_symbol(EventType.MARKET_TICK, symbol, self._on_market_tick)
                        # Track subscription
                        if symbol not in self._symbol_subscriptions:
                            self._symbol_subscriptions[symbol] = set()
                        self._symbol_subscriptions[symbol].add(strategy_id)
                
                return True
            return False
    
    def stop_strategy(self, strategy_id: str) -> bool:
        """
        Stop a strategy and unsubscribe from its symbols
        
        Args:
            strategy_id: Strategy ID
            
        Returns:
            True if stopped, False otherwise
        """
        with self._lock:
            strategy = self.strategies.get(strategy_id)
            if strategy:
                # Unsubscribe from symbols
                required_symbols = strategy.get_required_symbols()
                if required_symbols:
                    for symbol in required_symbols:
                        # Remove from tracking
                        if symbol in self._symbol_subscriptions:
                            self._symbol_subscriptions[symbol].discard(strategy_id)
                            # If no more strategies need this symbol, unsubscribe
                            if not self._symbol_subscriptions[symbol]:
                                self.event_bus.unsubscribe_from_symbol(EventType.MARKET_TICK, symbol, self._on_market_tick)
                                del self._symbol_subscriptions[symbol]
                
                strategy.stop()
                return True
            return False
    
    def get_strategy(self, strategy_id: str) -> Optional[BaseStrategy]:
        """Get strategy by ID"""
        with self._lock:
            return self.strategies.get(strategy_id)
    
    def get_all_strategies(self) -> Dict[str, BaseStrategy]:
        """Get all registered strategies"""
        with self._lock:
            return self.strategies.copy()
    
    def subscribe_strategy_to_symbol(self, strategy_id: str, symbol: str):
        """
        Dynamically subscribe a strategy to an additional symbol
        
        Args:
            strategy_id: Strategy ID
            symbol: Symbol to subscribe to
        """
        with self._lock:
            strategy = self.strategies.get(strategy_id)
            if strategy and strategy.status == "RUNNING":
                # Subscribe to symbol via EventBus
                self.event_bus.subscribe_to_symbol(EventType.MARKET_TICK, symbol, self._on_market_tick)
                # Track subscription
                if symbol not in self._symbol_subscriptions:
                    self._symbol_subscriptions[symbol] = set()
                self._symbol_subscriptions[symbol].add(strategy_id)
                print(f"Strategy {strategy_id} subscribed to symbol {symbol}")
    
    def unsubscribe_strategy_from_symbol(self, strategy_id: str, symbol: str):
        """
        Unsubscribe a strategy from a symbol
        
        Args:
            strategy_id: Strategy ID
            symbol: Symbol to unsubscribe from
        """
        with self._lock:
            if symbol in self._symbol_subscriptions:
                self._symbol_subscriptions[symbol].discard(strategy_id)
                # If no more strategies need this symbol, unsubscribe
                if not self._symbol_subscriptions[symbol]:
                    self.event_bus.unsubscribe_from_symbol(EventType.MARKET_TICK, symbol, self._on_market_tick)
                    del self._symbol_subscriptions[symbol]
                    print(f"Unsubscribed from symbol {symbol} (no more strategies)")
    
    def _on_market_tick(self, event: Event):
        """Handle market tick event - route to strategies subscribed to this symbol"""
        symbol = event.data.get('symbol', '')
        if not symbol:
            return
        
        # Find strategies that need this symbol (exact match only)
        strategies_to_notify = []
        with self._lock:
            # Check exact symbol match only
            if symbol in self._symbol_subscriptions:
                for strategy_id in self._symbol_subscriptions[symbol]:
                    strategy = self.strategies.get(strategy_id)
                    if strategy and strategy.status == "RUNNING":
                        strategies_to_notify.append(strategy)
        
        # Route to strategies via thread pool
        for strategy in strategies_to_notify:
            subscribed_types = strategy.get_subscribed_event_types()
            if EventType.MARKET_TICK in subscribed_types:
                self.executor.submit(self._process_strategy_event, strategy, event)
    
    def _on_market_candle(self, event: Event):
        """Handle market candle event - route to subscribed strategies"""
        self._route_event_to_strategies(event, EventType.MARKET_CANDLE)
    
    def _on_timer_event(self, event: Event):
        """Handle timer event - route to subscribed strategies"""
        self._route_event_to_strategies(event, EventType.TIMER_EVENT)
    
    def _on_user_command(self, event: Event):
        """Handle user command event"""
        command = event.data.get("command")
        strategy_id = event.data.get("strategy_id")
        
        if command == "START_STRATEGY" and strategy_id:
            self.start_strategy(strategy_id)
        elif command == "STOP_STRATEGY" and strategy_id:
            self.stop_strategy(strategy_id)
    
    def _route_event_to_strategies(self, event: Event, event_type: EventType):
        """
        Route event to strategies that are subscribed to it
        
        Args:
            event: Event to route
            event_type: Type of event
        """
        with self._lock:
            strategies = list(self.strategies.values())
        
        # Submit event processing to thread pool for each running strategy
        for strategy in strategies:
            if strategy.status == "RUNNING":
                # Check if strategy subscribes to this event type
                subscribed_types = strategy.get_subscribed_event_types()
                if event_type in subscribed_types:
                    # Submit to thread pool - acquire thread, process, release
                    self.executor.submit(self._process_strategy_event, strategy, event)
    
    def _process_strategy_event(self, strategy: BaseStrategy, event: Event):
        """
        Process event for a strategy (runs in thread pool)
        
        Args:
            strategy: Strategy instance
            event: Event to process
        """
        try:
            # Strategy's on_event will be called (which is already subscribed to event bus)
            # But we can also call it directly here for thread pool execution
            if strategy.status == "RUNNING":
                strategy._on_event(event)
        except Exception as e:
            print(f"Error processing event for strategy {strategy.strategy_id}: {e}")
    
    def shutdown(self):
        """Shutdown strategy manager"""
        with self._lock:
            # Stop all strategies
            for strategy in list(self.strategies.values()):
                strategy.stop()
            # Shutdown thread pool
            self.executor.shutdown(wait=True)
            print("Strategy Manager shut down")

