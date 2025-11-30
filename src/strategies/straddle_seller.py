"""
9:20 AM Straddle Seller Strategy
"""
from datetime import datetime, time
from typing import Optional
from .base_strategy import BaseStrategy
from ..core.event_bus import Event, EventType


class StraddleSellerStrategy(BaseStrategy):
    """
    Strategy: At 9:20 AM, sell ATM straddle
    - Stop loss: 25% of premium
    - Target: 50% of combined premium
    - Square off at 3:10 PM if not hit
    """
    
    def __init__(self, strategy_id: str, simulator, event_bus, config: dict = None, logger=None, alert_service=None, data_loader=None):
        """
        Initialize straddle seller strategy
        
        Args:
            strategy_id: Strategy ID
            simulator: XTS Simulator
            event_bus: Event Bus
            config: Strategy configuration dictionary
            logger: Strategy logger instance
            alert_service: Optional alert service for trade notifications
            data_loader: Optional data loader for finding actual option symbols
        """
        super().__init__(strategy_id, simulator, event_bus, alert_service)
        self.config = config or {}
        self.logger = logger
        self.data_loader = data_loader
        
        # Load config with defaults
        self.symbol = self.config.get('symbol', 'NIFTY')
        entry_time_str = self.config.get('entry_time', '09:20:00')
        exit_time_str = self.config.get('exit_time', '15:10:00')
        self.entry_time = time(*map(int, entry_time_str.split(':')))
        self.exit_time = time(*map(int, exit_time_str.split(':')))
        self.premium_percentage = self.config.get('premium_percentage', 0.01)
        self.stop_loss_percentage = self.config.get('stop_loss_percentage', 0.25)
        self.target_percentage = self.config.get('target_percentage', 0.50)
        self.lot_size = self.config.get('lot_size', 1)
        self.test_mode = self.config.get('test_mode', False)
        self.test_entry_delay_seconds = self.config.get('test_entry_delay_seconds', 5)
        self.strike_interval = self.config.get('strike_interval', 50)  # Strike rounding interval (default 50 for NIFTY)
        self._test_entry_triggered = False
        self.start_time: Optional[datetime] = None  # Track when strategy started for test mode
        self.entry_time_actual: Optional[datetime] = None  # Track actual entry time for test mode square off
        
        self.entry_done = False
        self.square_off_done = False  # Guard to prevent multiple square offs
        self.call_order_id: Optional[str] = None
        self.put_order_id: Optional[str] = None
        self.call_symbol: Optional[str] = None
        self.put_symbol: Optional[str] = None
        self.call_premium = 0.0
        self.put_premium = 0.0
        self.combined_premium = 0.0
        self.current_call_price = 0.0  # Current market price of call option
        self.current_put_price = 0.0   # Current market price of put option
        self.stop_loss_price = 0.0
        self.target_price = 0.0
        self.current_price = 0.0
        self.strategy_manager = None  # Will be set by strategy manager or main
    
    def get_subscribed_event_types(self) -> list:
        """Return subscribed event types"""
        return [EventType.MARKET_TICK, EventType.TIMER_EVENT]
    
    def get_required_symbols(self) -> list:
        """Return list of symbols this strategy needs to receive market ticks for"""
        # Subscribe to the base symbol (e.g., "NIFTY")
        # The EventBus will also deliver option symbols that start with this symbol (e.g., "NIFTY_25000CE")
        return [self.symbol]
    
    def start(self):
        """Start the strategy and check initial entry conditions"""
        super().start()
        
        # Record start time for test mode timing
        self.start_time = datetime.now()
        
        # Don't check entry on start - wait for market data events
        # This prevents using stale or incorrect prices
        if self.logger:
            if self.test_mode:
                self.logger.info("Strategy started in test mode - will enter in 30 seconds, square off 1 minute after entry")
            else:
                self.logger.info("Strategy started - waiting for market data events to trigger entry")
    
    def on_event(self, event: Event):
        """Handle events"""
        if event.event_type == EventType.MARKET_TICK:
            self._on_market_tick(event)
        elif event.event_type == EventType.TIMER_EVENT:
            self._on_timer_event(event)
    
    def _on_market_tick(self, event: Event):
        """Handle market tick - processes spot and option symbols"""
        data = event.data
        symbol = data.get("symbol", "")
        price = data.get("price", 0.0)
        
        if self.logger:
            self.logger.debug(f"Received market tick: {symbol} @ {price}")
        
        # Handle spot price updates
        if symbol == self.symbol:
            self.current_price = price
            if self.logger:
                self.logger.info(f"Updated price for {self.symbol}: {price:.2f}")
        
        # Handle option price updates (for stop loss monitoring)
        elif symbol == self.call_symbol:
            self.current_call_price = price
            if self.logger:
                self.logger.debug(f"Updated call option price: {symbol} @ {price:.2f}")
            # Check exit conditions when we receive option price updates
            if self.entry_done and not self.square_off_done:
                self._check_exit_conditions()
        
        elif symbol == self.put_symbol:
            self.current_put_price = price
            if self.logger:
                self.logger.debug(f"Updated put option price: {symbol} @ {price:.2f}")
            # Check exit conditions when we receive option price updates
            if self.entry_done and not self.square_off_done:
                self._check_exit_conditions()
        
        # If it's neither spot nor our options, ignore
        else:
            return
        
        # Check entry time on market ticks (in case timer events don't fire at the right time)
        if not self.test_mode and not self.entry_done:
            current_time = datetime.now().time()
            if self.logger:
                self.logger.debug(f"Checking entry time: current={current_time}, entry_time={self.entry_time}, test_mode={self.test_mode}, entry_done={self.entry_done}")
            if current_time >= self.entry_time:
                if self.logger:
                    self.logger.info(f"Entry time reached ({self.entry_time}) on market tick at {current_time}, attempting entry")
                self._enter_straddle()
            elif self.logger:
                self.logger.debug(f"Entry time not reached yet: current={current_time} < entry={self.entry_time}")
        
        # Test mode entry is handled in _on_timer_event based on elapsed time
        
        # Check stop loss and target if position is open
        if self.entry_done:
            self._check_exit_conditions()
    
    def _on_timer_event(self, event: Event):
        """Handle timer event"""
        if self.logger:
            self.logger.debug(f"Received timer event: {event.data}")
        
        if self.test_mode:
            # In test mode: enter 30 seconds after start, square off 1 minute after entry
            if not self.start_time:
                return
            
            current_time = datetime.now()
            elapsed_seconds = (current_time - self.start_time).total_seconds()
            
            # Entry: 30 seconds after start
            if not self.entry_done and elapsed_seconds >= 30:
                if self.current_price > 0:
                    if self.logger:
                        self.logger.info(f"Test mode: Entry triggered at {elapsed_seconds:.1f} seconds after start")
                    self._enter_straddle()
                elif self.logger:
                    self.logger.debug(f"Test mode: Waiting for market data (elapsed: {elapsed_seconds:.1f}s)")
            
            # Square off: 1 minute (60 seconds) after entry
            if self.entry_done and not self.square_off_done and self.entry_time_actual:
                time_since_entry = (current_time - self.entry_time_actual).total_seconds()
                if time_since_entry >= 60:
                    if self.logger:
                        self.logger.info(f"Test mode: Square off triggered at {time_since_entry:.1f} seconds after entry")
                    self._square_off_straddle()
            
            return
        
        # Normal mode: use configured entry/exit times
        current_time_only = datetime.now().time()
        
        # Entry at configured time
        if current_time_only >= self.entry_time and not self.entry_done:
            if self.logger:
                self.logger.info(f"Timer triggered entry at {current_time_only}")
            self._enter_straddle()
        
        # Exit at configured time
        if current_time_only >= self.exit_time and self.entry_done and not self.square_off_done:
            if self.logger:
                self.logger.info(f"Timer triggered exit at {current_time_only}")
            self._square_off_straddle()
    
    def _enter_straddle(self):
        """Enter straddle position at 9:20 AM"""
        # Prevent multiple entries (race condition protection)
        if self.entry_done:
            if self.logger:
                self.logger.debug("Entry already done, skipping")
            return
        
        # Validate price before entry
        if self.current_price == 0:
            if self.logger:
                self.logger.warning("No market price available for entry")
            return
        
        # Check if we've received at least one market tick for this symbol
        if not self.simulator.has_received_first_tick(self.symbol):
            if self.logger:
                self.logger.warning(f"No market data received yet for {self.symbol}, skipping entry")
            return
        
        # Validate price is reasonable (should be > 0 and reasonable for the symbol)
        # For NIFTY, should be > 1000, but we'll use a more general check
        if self.current_price < 100:  # Minimum reasonable price
            if self.logger:
                self.logger.warning(f"Price {self.current_price:.2f} seems too low for {self.symbol}, skipping entry")
            return
        
        # Find ATM strike (round to nearest strike_interval)
        atm_strike = round(self.current_price / self.strike_interval) * self.strike_interval
        
        # Validate strike is reasonable
        if atm_strike <= 0:
            if self.logger:
                self.logger.error(f"Invalid ATM strike calculated: {atm_strike} from price {self.current_price:.2f}")
            return
        
        if self.logger:
            self.logger.info(f"Calculating ATM strike: price={self.current_price:.2f}, strike={atm_strike}")
        
        # Calculate premiums (simplified - in real scenario, use option pricing)
        # For simulation, use a percentage of spot price
        call_premium = self.current_price * self.premium_percentage
        put_premium = self.current_price * self.premium_percentage
        
        self.call_premium = call_premium
        self.put_premium = put_premium
        self.combined_premium = call_premium + put_premium
        
        # Calculate stop loss and target based on configured percentages
        # Stop loss: if premium goes up by stop_loss_percentage, we hit stop loss
        self.stop_loss_price = self.combined_premium * (1 + self.stop_loss_percentage)
        # Target: if premium goes down by target_percentage, we hit target
        self.target_price = self.combined_premium * (1 - self.target_percentage)
        
        # Set entry_done FIRST to prevent race conditions (before placing orders)
        self.entry_done = True
        self.entry_time_actual = datetime.now()  # Track actual entry time for test mode
        self.square_off_done = False  # Reset square off flag when entering new position
        
        # Find actual option symbols from data loader
        # This resolves the mismatch between strategy symbols (NIFTY_CE_25900) 
        # and actual option symbols (NIFTY29DEC25900CE)
        # Only considers options that have market data available
        actual_call_symbol = None
        actual_put_symbol = None
        
        if self.data_loader:
            # Pass market_data_tokens to ensure we only get options with data
            actual_call_symbol = self.data_loader.find_option_symbol(
                self.symbol, atm_strike, "CE", 
                market_data_tokens=self.data_loader.market_data_tokens
            )
            actual_put_symbol = self.data_loader.find_option_symbol(
                self.symbol, atm_strike, "PE",
                market_data_tokens=self.data_loader.market_data_tokens
            )
            
            if actual_call_symbol and actual_put_symbol:
                if self.logger:
                    self.logger.info(f"Found actual option symbols: Call={actual_call_symbol}, Put={actual_put_symbol}")
            else:
                if self.logger:
                    self.logger.warning(f"Could not find actual option symbols for strike {atm_strike}, using constructed names")
        
        # Use actual symbols if found, otherwise fall back to constructed names
        call_symbol = actual_call_symbol or f"{self.symbol}_CE_{int(atm_strike)}"
        put_symbol = actual_put_symbol or f"{self.symbol}_PE_{int(atm_strike)}"
        
        self.call_symbol = call_symbol
        self.put_symbol = put_symbol
        
        # Get market prices for the options (use actual option prices, not calculated premium)
        call_market_price = self.simulator.get_market_data(call_symbol)
        put_market_price = self.simulator.get_market_data(put_symbol)
        
        # If market data not available, use calculated premium as fallback
        if call_market_price is None or call_market_price <= 0:
            call_market_price = call_premium
            if self.logger:
                self.logger.warning(f"No market data for {call_symbol}, using calculated premium: {call_premium:.2f}")
        else:
            if self.logger:
                self.logger.info(f"Using market price for {call_symbol}: {call_market_price:.2f}")
        
        if put_market_price is None or put_market_price <= 0:
            put_market_price = put_premium
            if self.logger:
                self.logger.warning(f"No market data for {put_symbol}, using calculated premium: {put_premium:.2f}")
        else:
            if self.logger:
                self.logger.info(f"Using market price for {put_symbol}: {put_market_price:.2f}")
        
        # Update stored premiums with actual market prices for stop loss calculations
        self.call_premium = call_market_price
        self.put_premium = put_market_price
        self.combined_premium = call_market_price + put_market_price
        
        # Recalculate stop loss and target based on actual market prices
        self.stop_loss_price = self.combined_premium * (1 + self.stop_loss_percentage)
        self.target_price = self.combined_premium * (1 - self.target_percentage)
        
        # Sell ATM Call at market price
        self.call_order_id = self.place_order(
            symbol=call_symbol,
            side="SELL",
            quantity=self.lot_size,
            price=call_market_price,
            order_type="LIMIT"
        )
        
        # Sell ATM Put at market price
        self.put_order_id = self.place_order(
            symbol=put_symbol,
            side="SELL",
            quantity=self.lot_size,
            price=put_market_price,
            order_type="LIMIT"
        )
        
        # Subscribe to option symbols to monitor prices for stop loss
        # Subscribe via event bus (will be routed through StrategyManager's thread pool)
        from ..core.event_bus import EventType
        self.event_bus.subscribe_to_symbol(EventType.MARKET_TICK, call_symbol, self._on_market_tick)
        self.event_bus.subscribe_to_symbol(EventType.MARKET_TICK, put_symbol, self._on_market_tick)
        if self.logger:
            self.logger.info(f"Subscribed to option symbols for stop loss monitoring: {call_symbol}, {put_symbol}")
        
        log_msg = (f"Straddle entered at {atm_strike}, Premium: {self.combined_premium:.2f} "
                   f"(Call: {call_market_price:.2f}, Put: {put_market_price:.2f}), "
                   f"SL: {self.stop_loss_price:.2f}, Target: {self.target_price:.2f}")
        if self.logger:
            self.logger.info(log_msg)
            self.logger.log_order(self.call_order_id, "PLACED", {"symbol": call_symbol, "side": "SELL", "price": call_market_price})
            self.logger.log_order(self.put_order_id, "PLACED", {"symbol": put_symbol, "side": "SELL", "price": put_market_price})
        print(f"[{self.strategy_id}] {log_msg}")
    
    def _check_exit_conditions(self):
        """Check if stop loss or target is hit using actual option prices"""
        positions = self.get_positions()
        if not positions:
            return
        
        # Calculate current premium value from actual option prices
        # If we have option prices, use them; otherwise fall back to entry premium
        if self.current_call_price > 0 and self.current_put_price > 0:
            current_premium_value = self.current_call_price + self.current_put_price
            if self.logger:
                self.logger.debug(f"Current premium: Call={self.current_call_price:.2f}, Put={self.current_put_price:.2f}, Total={current_premium_value:.2f}")
        else:
            # Fallback: use entry premium if option prices not available yet
            current_premium_value = self.combined_premium
            if self.logger:
                self.logger.debug(f"Using entry premium (option prices not available): {current_premium_value:.2f}")
        
        # Check stop loss (premium goes up by stop_loss_percentage)
        if current_premium_value >= self.stop_loss_price:
            if self.logger:
                self.logger.warning(f"Stop loss hit! Current premium: {current_premium_value:.2f}, SL level: {self.stop_loss_price:.2f}")
            print(f"[{self.strategy_id}] Stop loss hit at {current_premium_value:.2f} (SL: {self.stop_loss_price:.2f})")
            self._square_off_straddle()
            return
        
        # Check target (premium goes down by target_percentage)
        if current_premium_value <= self.target_price:
            if self.logger:
                self.logger.info(f"Target hit! Current premium: {current_premium_value:.2f}, Target level: {self.target_price:.2f}")
            print(f"[{self.strategy_id}] Target hit at {current_premium_value:.2f} (Target: {self.target_price:.2f})")
            self._square_off_straddle()
            return
    
    def _square_off_straddle(self):
        """Square off all positions"""
        # Prevent multiple square offs (race condition protection)
        if self.square_off_done:
            if self.logger:
                self.logger.debug("Square off already done, skipping")
            return
        
        positions = self.get_positions()
        if not positions:
            if self.logger:
                self.logger.debug("No positions to square off")
            self.square_off_done = True
            self.entry_done = False
            return
        
        # Set flag immediately to prevent race conditions
        self.square_off_done = True
        
        if self.logger:
            self.logger.info(f"Squaring off {len(positions)} positions")
        
        # Close all positions
        for pos in positions:
            # Get current market price for this option symbol (not spot price)
            option_price = self.simulator.get_market_data(pos.symbol)
            if option_price is None or option_price <= 0:
                # Fallback: use position's current price or average price
                option_price = pos.current_price if pos.current_price > 0 else pos.average_price
                if self.logger:
                    self.logger.warning(f"No market data for {pos.symbol}, using price {option_price:.2f}")
            
            # Place opposite order to close
            # If we sold (quantity < 0), we need to buy to close
            # If we bought (quantity > 0), we need to sell to close
            side = "BUY" if pos.quantity < 0 else "SELL"
            
            if self.logger:
                self.logger.info(f"Closing {pos.symbol}: {side} {abs(pos.quantity)} @ {option_price:.2f}")
            
            self.place_order(
                symbol=pos.symbol,
                side=side,
                quantity=abs(pos.quantity),
                price=option_price,
                order_type="MARKET"
            )
        
        if self.logger:
            self.logger.info(f"Straddle squared off: {len(positions)} positions closed")
        print(f"[{self.strategy_id}] Straddle squared off: {len(positions)} positions closed")
        
        # Unsubscribe from option symbols
        from ..core.event_bus import EventType
        if self.call_symbol:
            self.event_bus.unsubscribe_from_symbol(EventType.MARKET_TICK, self.call_symbol, self._on_market_tick)
        if self.put_symbol:
            self.event_bus.unsubscribe_from_symbol(EventType.MARKET_TICK, self.put_symbol, self._on_market_tick)
        if self.logger and (self.call_symbol or self.put_symbol):
            self.logger.info(f"Unsubscribed from option symbols: {self.call_symbol}, {self.put_symbol}")
        
        # Reset state
        self.entry_done = False
        self.call_symbol = None
        self.put_symbol = None
        self.current_call_price = 0.0
        self.current_put_price = 0.0

