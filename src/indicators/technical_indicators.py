"""
Technical Indicators - Bollinger Bands, RSI, EMA
"""
from typing import List
import numpy as np


def calculate_ema(prices: List[float], period: int) -> List[float]:
    """
    Calculate Exponential Moving Average
    
    Args:
        prices: List of prices
        period: EMA period
        
    Returns:
        List of EMA values
    """
    if len(prices) < period:
        return [None] * len(prices)
    
    ema_values = []
    multiplier = 2.0 / (period + 1)
    
    # First EMA value is SMA
    sma = sum(prices[:period]) / period
    ema_values.extend([None] * (period - 1))
    ema_values.append(sma)
    
    # Calculate subsequent EMA values
    for i in range(period, len(prices)):
        ema = (prices[i] - ema_values[-1]) * multiplier + ema_values[-1]
        ema_values.append(ema)
    
    return ema_values


def calculate_rsi(prices: List[float], period: int = 14) -> List[float]:
    """
    Calculate Relative Strength Index
    
    Args:
        prices: List of prices
        period: RSI period (default 14)
        
    Returns:
        List of RSI values (0-100)
    """
    if len(prices) < period + 1:
        return [None] * len(prices)
    
    rsi_values = [None] * period
    
    # Calculate price changes
    deltas = [prices[i] - prices[i-1] for i in range(1, len(prices))]
    
    # Separate gains and losses
    gains = [delta if delta > 0 else 0 for delta in deltas]
    losses = [-delta if delta < 0 else 0 for delta in deltas]
    
    # Calculate initial average gain and loss
    avg_gain = sum(gains[:period]) / period
    avg_loss = sum(losses[:period]) / period
    
    if avg_loss == 0:
        rsi = 100
    else:
        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
    
    rsi_values.append(rsi)
    
    # Calculate subsequent RSI values using Wilder's smoothing
    for i in range(period + 1, len(prices)):
        gain = gains[i-1]
        loss = losses[i-1]
        
        avg_gain = (avg_gain * (period - 1) + gain) / period
        avg_loss = (avg_loss * (period - 1) + loss) / period
        
        if avg_loss == 0:
            rsi = 100
        else:
            rs = avg_gain / avg_loss
            rsi = 100 - (100 / (1 + rs))
        
        rsi_values.append(rsi)
    
    return rsi_values


def calculate_bollinger_bands(prices: List[float], period: int = 20, 
                              num_std: float = 2.0) -> tuple:
    """
    Calculate Bollinger Bands
    
    Args:
        prices: List of prices
        period: Moving average period (default 20)
        num_std: Number of standard deviations (default 2.0)
        
    Returns:
        Tuple of (upper_band, middle_band, lower_band) lists
    """
    if len(prices) < period:
        return ([None] * len(prices), [None] * len(prices), [None] * len(prices))
    
    upper_band = []
    middle_band = []
    lower_band = []
    
    # Calculate SMA and standard deviation for each window
    for i in range(len(prices)):
        if i < period - 1:
            upper_band.append(None)
            middle_band.append(None)
            lower_band.append(None)
        else:
            window = prices[i - period + 1:i + 1]
            sma = sum(window) / period
            std = np.std(window)
            
            middle_band.append(sma)
            upper_band.append(sma + (num_std * std))
            lower_band.append(sma - (num_std * std))
    
    return (upper_band, middle_band, lower_band)


def get_latest_value(values: List[float]) -> float:
    """Get latest non-None value from list"""
    for value in reversed(values):
        if value is not None:
            return value
    return None

