"""
Enhanced Logging System
"""
import logging
from pathlib import Path
from datetime import datetime
from typing import Optional


class StrategyLogger:
    """
    Logger for individual strategies
    """
    
    def __init__(self, strategy_id: str, log_dir: str):
        """
        Initialize strategy logger
        
        Args:
            strategy_id: Strategy identifier
            log_dir: Log directory
        """
        self.strategy_id = strategy_id
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)
        
        # Create logger
        self.logger = logging.getLogger(f"strategy_{strategy_id}")
        self.logger.setLevel(logging.DEBUG)
        
        # Remove existing handlers
        self.logger.handlers = []
        
        # File handler
        log_file = self.log_dir / f"{strategy_id}.log"
        file_handler = logging.FileHandler(log_file, mode='a')
        file_handler.setLevel(logging.DEBUG)
        
        # Formatter
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(formatter)
        self.logger.addHandler(file_handler)
    
    def debug(self, message: str):
        """Log debug message"""
        self.logger.debug(message)
    
    def info(self, message: str):
        """Log info message"""
        self.logger.info(message)
    
    def warning(self, message: str):
        """Log warning message"""
        self.logger.warning(message)
    
    def error(self, message: str):
        """Log error message"""
        self.logger.error(message)
    
    def log_event(self, event_type: str, data: dict):
        """Log strategy event"""
        self.info(f"EVENT: {event_type} - {data}")
    
    def log_order(self, order_id: str, action: str, details: dict):
        """Log order action"""
        self.info(f"ORDER {action}: {order_id} - {details}")
    
    def log_position(self, action: str, details: dict):
        """Log position action"""
        self.info(f"POSITION {action}: {details}")
    
    def log_indicator(self, indicators: dict):
        """Log indicator values"""
        self.debug(f"INDICATORS: {indicators}")


class ServerLogger:
    """
    Logger for server/system events
    """
    
    def __init__(self, log_dir: str):
        """
        Initialize server logger
        
        Args:
            log_dir: Log directory
        """
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)
        
        # Create logger
        self.logger = logging.getLogger("server")
        self.logger.setLevel(logging.INFO)
        
        # Remove existing handlers
        self.logger.handlers = []
        
        # File handler
        log_file = self.log_dir / f"server_{datetime.now().strftime('%Y%m%d')}.log"
        file_handler = logging.FileHandler(log_file, mode='a')
        file_handler.setLevel(logging.INFO)
        
        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.INFO)
        
        # Formatter
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)
        
        self.logger.addHandler(file_handler)
        self.logger.addHandler(console_handler)
    
    def info(self, message: str):
        """Log info message"""
        self.logger.info(message)
    
    def warning(self, message: str):
        """Log warning message"""
        self.logger.warning(message)
    
    def error(self, message: str):
        """Log error message"""
        self.logger.error(message)
    
    def debug(self, message: str):
        """Log debug message"""
        self.logger.debug(message)


