"""
Position Manager - Tracks positions with strategy ID tags
"""
from typing import Dict, List, Optional
from dataclasses import dataclass, field
from datetime import datetime
import threading


@dataclass
class Position:
    """Position data structure"""
    strategy_id: str
    symbol: str
    quantity: int  # Positive for long, negative for short
    average_price: float
    current_price: float = 0.0
    unrealized_pnl: float = 0.0
    realized_pnl: float = 0.0
    margin_used: float = 0.0
    timestamp: datetime = field(default_factory=datetime.now)
    last_updated: datetime = field(default_factory=datetime.now)


class PositionManager:
    """
    Shared position manager with strategy ID tags
    """
    
    def __init__(self):
        self._positions: Dict[str, Position] = {}  # key: (strategy_id, symbol)
        self._lock = threading.RLock()
    
    def _get_key(self, strategy_id: str, symbol: str) -> str:
        """Generate position key"""
        return f"{strategy_id}:{symbol}"
    
    def update_position(self, strategy_id: str, symbol: str, quantity: int, 
                       price: float, current_price: float = None):
        """
        Update position (add or reduce)
        
        Args:
            strategy_id: Strategy ID
            symbol: Symbol
            quantity: Quantity to add (positive) or reduce (negative)
            price: Execution price
            current_price: Current market price (for PnL calculation)
        """
        with self._lock:
            key = self._get_key(strategy_id, symbol)
            
            if key in self._positions:
                pos = self._positions[key]
                # Calculate new average price
                total_qty = pos.quantity
                total_value = pos.quantity * pos.average_price
                
                new_qty = total_qty + quantity
                new_value = total_value + (quantity * price)
                
                if new_qty == 0:
                    # Position closed
                    del self._positions[key]
                else:
                    pos.average_price = new_value / new_qty
                    pos.quantity = new_qty
                    pos.last_updated = datetime.now()
                    if current_price:
                        pos.current_price = current_price
                        pos.unrealized_pnl = (current_price - pos.average_price) * pos.quantity
            else:
                # New position
                if quantity != 0:
                    pos = Position(
                        strategy_id=strategy_id,
                        symbol=symbol,
                        quantity=quantity,
                        average_price=price,
                        current_price=current_price or price,
                        timestamp=datetime.now()
                    )
                    if current_price:
                        pos.unrealized_pnl = (current_price - price) * quantity
                    self._positions[key] = pos
    
    def update_price(self, symbol: str, price: float):
        """
        Update current price for all positions of a symbol
        
        Args:
            symbol: Symbol to update
            price: Current market price
        """
        with self._lock:
            for pos in self._positions.values():
                if pos.symbol == symbol:
                    pos.current_price = price
                    pos.unrealized_pnl = (price - pos.average_price) * pos.quantity
                    pos.last_updated = datetime.now()
    
    def get_position(self, strategy_id: str, symbol: str) -> Optional[Position]:
        """Get position for strategy and symbol"""
        with self._lock:
            key = self._get_key(strategy_id, symbol)
            return self._positions.get(key)
    
    def get_strategy_positions(self, strategy_id: str) -> List[Position]:
        """Get all positions for a strategy"""
        with self._lock:
            return [pos for pos in self._positions.values() 
                   if pos.strategy_id == strategy_id]
    
    def get_all_positions(self) -> List[Position]:
        """Get all positions"""
        with self._lock:
            return list(self._positions.values())
    
    def get_symbol_positions(self, symbol: str) -> List[Position]:
        """Get all positions for a symbol (across all strategies)"""
        with self._lock:
            return [pos for pos in self._positions.values() if pos.symbol == symbol]
    
    def close_position(self, strategy_id: str, symbol: str) -> Optional[Position]:
        """Close a position"""
        with self._lock:
            key = self._get_key(strategy_id, symbol)
            return self._positions.pop(key, None)
    
    def close_all_strategy_positions(self, strategy_id: str) -> List[Position]:
        """Close all positions for a strategy"""
        with self._lock:
            positions = [pos for pos in self._positions.values() 
                        if pos.strategy_id == strategy_id]
            for pos in positions:
                key = self._get_key(strategy_id, pos.symbol)
                self._positions.pop(key, None)
            return positions
    
    def calculate_total_pnl(self, strategy_id: str) -> float:
        """Calculate total PnL for a strategy"""
        with self._lock:
            positions = self.get_strategy_positions(strategy_id)
            return sum(pos.unrealized_pnl + pos.realized_pnl for pos in positions)

