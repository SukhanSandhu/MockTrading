"""
Mean Reversion Strategy - Bollinger Bands + RSI + EMA
"""
from typing import List, Optional
from collections import deque
from .base_strategy import BaseStrategy
from ..core.event_bus import Event, EventType
from ..indicators import calculate_bollinger_bands, calculate_rsi, calculate_ema, get_latest_value


class MeanReversionStrategy(BaseStrategy):
    """
    Mean Reversion Strategy:
    - Indicators: Bollinger Bands (20, 2), RSI (14), EMA (20)
    - Entry Long: Price touches lower BB, RSI < 30, Price > EMA
    - Entry Short: Price touches upper BB, RSI > 70, Price < EMA
    - Exit: Price crosses EMA back or RSI returns to 50
    - Square off at 3:15 PM
    """
    
    def __init__(self, strategy_id: str, simulator, event_bus, config: dict = None, logger=None, alert_service=None):
        """
        Initialize mean reversion strategy
        
        Args:
            strategy_id: Strategy ID
            simulator: XTS Simulator
            event_bus: Event Bus
            config: Strategy configuration dictionary
            logger: Strategy logger instance
            alert_service: Optional alert service for trade notifications
        """
        super().__init__(strategy_id, simulator, event_bus, alert_service)
        self.config = config or {}
        self.logger = logger
        
        # Load config with defaults
        self.symbol = self.config.get('symbol', 'NIFTY')
        self.bb_period = self.config.get('bb_period', 20)
        self.bb_std = self.config.get('bb_std', 2.0)
        self.rsi_period = self.config.get('rsi_period', 14)
        self.ema_period = self.config.get('ema_period', 20)
        self.lookback = self.config.get('lookback', 100)
        self.lot_size = self.config.get('lot_size', 1)
        self.long_rsi_threshold = self.config.get('long_rsi_threshold', 30)
        self.short_rsi_threshold = self.config.get('short_rsi_threshold', 70)
        self.bb_touch_tolerance = self.config.get('bb_touch_tolerance', 0.001)
        self.exit_rsi_level = self.config.get('exit_rsi_level', 50)
        self.use_alternative_entry = self.config.get('use_alternative_entry', False)
        self.alternative_rsi_long = self.config.get('alternative_rsi_long', 40)
        self.alternative_rsi_short = self.config.get('alternative_rsi_short', 60)
        exit_time_str = self.config.get('exit_time', '15:15:00')
        from datetime import time
        self.exit_time = time(*map(int, exit_time_str.split(':')))
        
        # Price history
        self.price_history: deque = deque(maxlen=self.lookback)
        
        # Indicator values
        self.bb_upper: List[float] = []
        self.bb_middle: List[float] = []
        self.bb_lower: List[float] = []
        self.rsi_values: List[float] = []
        self.ema_values: List[float] = []
        
        # Position tracking
        self.position_entry_price: Optional[float] = None
        self.position_side: Optional[str] = None  # "LONG" or "SHORT"
        self.exit_time = None  # 3:15 PM
    
    def get_subscribed_event_types(self) -> list:
        """Return subscribed event types"""
        return [EventType.MARKET_TICK, EventType.MARKET_CANDLE, EventType.TIMER_EVENT]
    
    def get_required_symbols(self) -> list:
        """Return list of symbols this strategy needs to receive market ticks for"""
        # Subscribe to the base symbol (e.g., "NIFTY")
        return [self.symbol]
    
    def on_event(self, event: Event):
        """Handle events"""
        if event.event_type == EventType.MARKET_TICK:
            self._on_market_tick(event)
        elif event.event_type == EventType.MARKET_CANDLE:
            self._on_market_candle(event)
        elif event.event_type == EventType.TIMER_EVENT:
            self._on_timer_event(event)
    
    def _on_market_tick(self, event: Event):
        """Handle market tick"""
        data = event.data
        symbol = data.get("symbol", "")
        price = data.get("price", 0.0)
        
        if self.logger:
            self.logger.debug(f"Received market tick: {symbol} @ {price}")
        
        # Check if symbol matches exactly (to avoid BANKNIFTY matching NIFTY)
        # Use exact match or check if symbol starts with self.symbol followed by underscore/space
        symbol_matches = (
            symbol == self.symbol or
            (symbol.startswith(self.symbol + "_") or symbol.startswith(self.symbol + " "))
        )
        
        if symbol_matches:
            if price > 0:
                self.price_history.append(price)
                if self.logger:
                    self.logger.debug(f"Added price to history: {price:.2f} (history length: {len(self.price_history)})")
                self._update_indicators()
                self._check_entry_exit()
    
    def _on_market_candle(self, event: Event):
        """Handle market candle (1-minute)"""
        # Recalculate indicators on new candle
        if len(self.price_history) > 0:
            self._update_indicators()
            self._check_entry_exit()
    
    def _on_timer_event(self, event: Event):
        """Handle timer event"""
        from datetime import datetime
        current_time = datetime.now().time()
        
        if current_time >= self.exit_time and self.position_side:
            self._square_off_position()
    
    def _update_indicators(self):
        """Update technical indicators"""
        if len(self.price_history) < max(self.bb_period, self.rsi_period, self.ema_period):
            return
        
        prices = list(self.price_history)
        
        # Calculate Bollinger Bands
        bb_upper, bb_middle, bb_lower = calculate_bollinger_bands(
            prices, self.bb_period, self.bb_std
        )
        self.bb_upper = bb_upper
        self.bb_middle = bb_middle
        self.bb_lower = bb_lower
        
        # Calculate RSI
        self.rsi_values = calculate_rsi(prices, self.rsi_period)
        
        # Calculate EMA
        self.ema_values = calculate_ema(prices, self.ema_period)
    
    def _check_entry_exit(self):
        """Check entry and exit conditions"""
        if len(self.price_history) == 0:
            return
        
        current_price = self.price_history[-1]
        
        # Get latest indicator values
        bb_upper = get_latest_value(self.bb_upper)
        bb_middle = get_latest_value(self.bb_middle)
        bb_lower = get_latest_value(self.bb_lower)
        rsi = get_latest_value(self.rsi_values)
        ema = get_latest_value(self.ema_values)
        
        if None in [bb_upper, bb_middle, bb_lower, rsi, ema]:
            return
        
        # Check exit conditions first
        if self.position_side:
            if self._should_exit(current_price, rsi, ema):
                self._square_off_position()
                return
        
        # Check entry conditions
        if not self.position_side:
            # Use alternative entry logic if enabled (simpler for testing)
            if self.use_alternative_entry:
                if self._should_enter_long_alternative(rsi, ema, current_price):
                    self._enter_long(current_price)
                elif self._should_enter_short_alternative(rsi, ema, current_price):
                    self._enter_short(current_price)
            else:
                # Standard entry logic
                if self._should_enter_long(current_price, bb_lower, rsi, ema):
                    self._enter_long(current_price)
                elif self._should_enter_short(current_price, bb_upper, rsi, ema):
                    self._enter_short(current_price)
    
    def _should_enter_long(self, price: float, bb_lower: float, rsi: float, ema: float) -> bool:
        """Check if should enter long position"""
        # Price touches lower BB, RSI < threshold, Price > EMA
        touches_lower_bb = abs(price - bb_lower) / max(abs(bb_lower), 1) < self.bb_touch_tolerance
        rsi_oversold = rsi < self.long_rsi_threshold
        price_above_ema = price > ema
        
        return touches_lower_bb and rsi_oversold and price_above_ema
    
    def _should_enter_short(self, price: float, bb_upper: float, rsi: float, ema: float) -> bool:
        """Check if should enter short position"""
        # Price touches upper BB, RSI > threshold, Price < EMA
        touches_upper_bb = abs(price - bb_upper) / max(abs(bb_upper), 1) < self.bb_touch_tolerance
        rsi_overbought = rsi > self.short_rsi_threshold
        price_below_ema = price < ema
        
        return touches_upper_bb and rsi_overbought and price_below_ema
    
    def _should_enter_long_alternative(self, rsi: float, ema: float, price: float) -> bool:
        """Alternative simpler entry logic for testing"""
        # Enter long if RSI is oversold and price is above EMA
        return rsi < self.alternative_rsi_long and price > ema
    
    def _should_enter_short_alternative(self, rsi: float, ema: float, price: float) -> bool:
        """Alternative simpler entry logic for testing"""
        # Enter short if RSI is overbought and price is below EMA
        return rsi > self.alternative_rsi_short and price < ema
    
    def _should_exit(self, price: float, rsi: float, ema: float) -> bool:
        """Check if should exit position"""
        if self.position_side == "LONG":
            # Exit long: Price crosses below EMA or RSI returns to exit level
            return price < ema or rsi >= self.exit_rsi_level
        elif self.position_side == "SHORT":
            # Exit short: Price crosses above EMA or RSI returns to exit level
            return price > ema or rsi <= self.exit_rsi_level
        return False
    
    def _enter_long(self, price: float):
        """Enter long position"""
        order_id = self.place_order(
            symbol=self.symbol,
            side="BUY",
            quantity=self.lot_size,
            price=price,
            order_type="MARKET"
        )
        self.position_entry_price = price
        self.position_side = "LONG"
        log_msg = f"Entered LONG at {price:.2f}"
        if self.logger:
            self.logger.info(log_msg)
            self.logger.log_order(order_id, "PLACED", {"symbol": self.symbol, "side": "BUY", "price": price})
        print(f"[{self.strategy_id}] {log_msg}")
    
    def _enter_short(self, price: float):
        """Enter short position"""
        order_id = self.place_order(
            symbol=self.symbol,
            side="SELL",
            quantity=self.lot_size,
            price=price,
            order_type="MARKET"
        )
        self.position_entry_price = price
        self.position_side = "SHORT"
        log_msg = f"Entered SHORT at {price:.2f}"
        if self.logger:
            self.logger.info(log_msg)
            self.logger.log_order(order_id, "PLACED", {"symbol": self.symbol, "side": "SELL", "price": price})
        print(f"[{self.strategy_id}] {log_msg}")
    
    def _square_off_position(self):
        """Square off current position"""
        positions = self.get_positions()
        if positions:
            for pos in positions:
                if pos.symbol == self.symbol:
                    side = "SELL" if pos.quantity > 0 else "BUY"
                    current_price = self.price_history[-1] if self.price_history else pos.current_price
                    self.place_order(
                        symbol=pos.symbol,
                        side=side,
                        quantity=abs(pos.quantity),
                        price=current_price,
                        order_type="MARKET"
                    )
            
            print(f"[{self.strategy_id}] Position squared off")
            self.position_side = None
            self.position_entry_price = None

