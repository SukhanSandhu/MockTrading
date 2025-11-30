"""
Market Data Feed Thread - Continuously feeds market data from pickle file
"""
import threading
import time
from datetime import datetime
from typing import Dict, List, Optional
from ..simulator import XTSSimulator
from ..core.event_bus import EventBus, EventType


class MarketDataFeedThread(threading.Thread):
    """
    Long-running thread that feeds market data from historical data
    """
    
    def __init__(self, simulator: XTSSimulator, event_bus: EventBus,
                 market_data: Dict, feed_speed: float = 1.0, strategy_manager=None):
        """
        Initialize market data feed thread
        
        Args:
            simulator: XTS Simulator instance
            event_bus: Event bus for publishing events
            market_data: Dictionary with OHLC data {token: [{'Minute': ..., 'Price': ...}]}
            feed_speed: Speed multiplier (1.0 = real-time, 10.0 = 10x speed)
            strategy_manager: Optional strategy manager to get active strategy symbols
        """
        super().__init__(daemon=True, name="MarketDataFeedThread")
        self.simulator = simulator
        self.event_bus = event_bus
        self.market_data = market_data
        self.feed_speed = feed_speed
        self.strategy_manager = strategy_manager
        self.running = False
        self.current_minute_index: Dict[str, int] = {}  # token -> current index
        self.token_to_symbol: Dict[str, str] = {}  # token -> symbol mapping
        self.symbol_to_tokens: Dict[str, List[str]] = {}  # symbol -> list of tokens
        self.priority_tokens: set = set()  # Tokens that match strategy symbols
    
    def set_token_mapping(self, token_to_symbol: Dict[str, str]):
        """Set token to symbol mapping"""
        self.token_to_symbol = token_to_symbol
        
        # Build reverse mapping: symbol -> tokens
        self.symbol_to_tokens = {}
        for token, symbol in token_to_symbol.items():
            if symbol not in self.symbol_to_tokens:
                self.symbol_to_tokens[symbol] = []
            self.symbol_to_tokens[symbol].append(token)
        
        # Find priority tokens (those matching strategy symbols)
        self._update_priority_tokens()
    
    def _update_priority_tokens(self):
        """Update priority tokens based on active strategy symbols"""
        if not self.strategy_manager:
            return
        
        self.priority_tokens = set()
        strategies = self.strategy_manager.get_all_strategies()
        
        for strategy in strategies.values():
            if strategy.status == "RUNNING" and hasattr(strategy, 'symbol'):
                strategy_symbol = strategy.symbol.upper()
                
                # Find tokens that match this symbol
                for symbol, tokens in self.symbol_to_tokens.items():
                    symbol_upper = symbol.upper()
                    if (strategy_symbol == symbol_upper or 
                        strategy_symbol in symbol_upper or 
                        symbol_upper in strategy_symbol):
                        self.priority_tokens.update(tokens)
                
                # Also try to find a token with most data points for this symbol
                if not self.priority_tokens:
                    # Fallback: use first token with most data
                    close_data = self.market_data.get('Close', {})
                    if close_data:
                        best_token = max(close_data.keys(), key=lambda t: len(close_data[t]))
                        self.priority_tokens.add(best_token)
                        # Update symbol mapping to use strategy symbol
                        self.token_to_symbol[best_token] = strategy.symbol
                        print(f"Market Data Feed: Using token {best_token} for symbol {strategy.symbol}")
        
        if self.priority_tokens:
            print(f"Market Data Feed: Priority tokens for active strategies: {len(self.priority_tokens)}")
    
    def run(self):
        """Main feed loop"""
        self.running = True
        print("Market Data Feed Thread started")
        
        # Initialize indices
        close_data = self.market_data.get('Close', {})
        for token in close_data.keys():
            self.current_minute_index[token] = 0
        
        print(f"Market Data Feed: Initialized {len(self.current_minute_index)} tokens")
        
        while self.running:
            try:
                # Update priority tokens periodically (in case strategies are added)
                if len([idx for idx in self.current_minute_index.values() if idx > 0]) % 50 == 0:
                    self._update_priority_tokens()
                
                # Process each token
                close_data = self.market_data.get('Close', {})
                
                # Process priority tokens first (those matching strategy symbols)
                tokens_to_process = list(close_data.keys())
                if self.priority_tokens:
                    # Sort: priority tokens first
                    tokens_to_process.sort(key=lambda t: t not in self.priority_tokens)
                
                for token in tokens_to_process:
                    if token not in self.current_minute_index:
                        continue
                    
                    idx = self.current_minute_index[token]
                    if idx >= len(close_data[token]):
                        continue
                    
                    data_point = close_data[token][idx]
                    minute_str = data_point.get('Minute', '')
                    price = data_point.get('Price', 0.0)
                    
                    if price <= 0:
                        self.current_minute_index[token] += 1
                        continue
                    
                    # Get symbol from mapping
                    symbol = self.token_to_symbol.get(token, f"TOKEN_{token}")
                    
                    # Update simulator
                    self.simulator.update_market_data(symbol, price)
                    
                    # Publish market tick event
                    self.event_bus.publish_event(
                        EventType.MARKET_TICK,
                        {
                            "symbol": symbol,
                            "token": token,
                            "price": price,
                            "timestamp": minute_str
                        }
                    )
                    
                    # Move to next data point
                    self.current_minute_index[token] += 1
                
                # Publish candle event periodically (every 5 ticks)
                if len([idx for idx in self.current_minute_index.values() if idx > 0]) % 5 == 0:
                    self.event_bus.publish_event(
                        EventType.MARKET_CANDLE,
                        {
                            "timestamp": datetime.now().isoformat()
                        }
                    )
                
                # Sleep based on feed speed
                time.sleep(1.0 / self.feed_speed)
                
            except Exception as e:
                print(f"Error in market data feed thread: {e}")
                time.sleep(1.0)
    
    def stop(self):
        """Stop the thread"""
        self.running = False
        print("Market Data Feed Thread stopped")
    
    def reset(self):
        """Reset feed to beginning"""
        for token in self.current_minute_index:
            self.current_minute_index[token] = 0

