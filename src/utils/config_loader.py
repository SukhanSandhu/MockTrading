"""
Configuration Loader - Loads and validates configuration from YAML file
"""
import yaml
from pathlib import Path
from typing import Dict, Any, Optional


class ConfigLoader:
    """
    Loads and manages configuration with default values
    """
    
    def __init__(self, config_file: str = "config.yaml"):
        """
        Initialize config loader
        
        Args:
            config_file: Path to config file
        """
        self.config_file = Path(config_file)
        self.config: Dict[str, Any] = {}
        self._load_config()
    
    def _load_config(self):
        """Load configuration from file"""
        if not self.config_file.exists():
            print(f"Warning: Config file {self.config_file} not found. Using defaults.")
            self.config = self._get_default_config()
            return
        
        try:
            with open(self.config_file, 'r') as f:
                self.config = yaml.safe_load(f) or {}
        except Exception as e:
            print(f"Error loading config file: {e}. Using defaults.")
            self.config = self._get_default_config()
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Get default configuration"""
        return {
            'simulator': {
                'slippage_bps': 5.0,
                'feed_speed': 10.0,
                'strategy_pool_size': 10,
                'report_interval': 60.0
            },
            'data': {
                'contract_file': 'Contract_File.csv',
                'market_data_file': 'One_Day_Data_For_Simulaion.pkl'
            },
            'logging': {
                'base_dir': 'logs',
                'strategy_log_dir': 'logs/strategyLog',
                'server_log_dir': 'logs/server',
                'reports_dir': 'logs/reports',
                'orders_dir': 'logs/orders'
            }
        }
    
    def get(self, *keys, default=None):
        """
        Get configuration value using dot notation
        
        Args:
            *keys: Keys to traverse (e.g., 'simulator', 'slippage_bps')
            default: Default value if not found
            
        Returns:
            Configuration value or default
        """
        value = self.config
        for key in keys:
            if isinstance(value, dict):
                value = value.get(key)
                if value is None:
                    return default
            else:
                return default
        return value if value is not None else default
    
    def get_strategy_config(self, strategy_name: str, config_block: str = "production") -> Dict[str, Any]:
        """
        Get strategy configuration
        
        Args:
            strategy_name: Strategy name (e.g., 'straddle_seller', 'mean_reversion')
            config_block: Configuration block (e.g., 'production', 'testing')
            
        Returns:
            Strategy configuration dictionary with defaults
        """
        strategy_config = self.get(strategy_name, config_block, default={})
        
        # Apply defaults based on strategy type
        if strategy_name == "straddle_seller":
            defaults = {
                'symbol': 'NIFTY',
                'entry_time': '09:20:00',
                'exit_time': '15:10:00',
                'premium_percentage': 0.01,
                'stop_loss_percentage': 0.25,
                'target_percentage': 0.50,
                'lot_size': 1,
                'test_mode': False,
                'test_entry_delay_seconds': 0,
                'strike_interval': 50  # Strike rounding interval (50 for NIFTY, 100 for BANKNIFTY)
            }
        elif strategy_name == "mean_reversion":
            defaults = {
                'symbol': 'NIFTY',
                'bb_period': 20,
                'bb_std': 2.0,
                'rsi_period': 14,
                'ema_period': 20,
                'lookback': 100,
                'lot_size': 1,
                'long_rsi_threshold': 30,
                'short_rsi_threshold': 70,
                'bb_touch_tolerance': 0.001,
                'exit_rsi_level': 50,
                'exit_time': '15:15:00',
                'test_mode': False
            }
        else:
            defaults = {}
        
        # Merge defaults with config
        result = defaults.copy()
        result.update(strategy_config)
        return result
    
    def get_simulator_config(self) -> Dict[str, Any]:
        """Get simulator configuration with defaults"""
        return {
            'slippage_bps': self.get('simulator', 'slippage_bps', default=5.0),
            'feed_speed': self.get('simulator', 'feed_speed', default=10.0),
            'strategy_pool_size': self.get('simulator', 'strategy_pool_size', default=10),
            'report_interval': self.get('simulator', 'report_interval', default=60.0)
        }
    
    def get_data_config(self) -> Dict[str, Any]:
        """Get data configuration with defaults"""
        return {
            'contract_file': self.get('data', 'contract_file', default='Contract_File.csv'),
            'market_data_file': self.get('data', 'market_data_file', default='One_Day_Data_For_Simulaion.pkl')
        }
    
    def get_logging_config(self) -> Dict[str, Any]:
        """Get logging configuration with defaults"""
        return {
            'base_dir': self.get('logging', 'base_dir', default='logs'),
            'strategy_log_dir': self.get('logging', 'strategy_log_dir', default='logs/strategyLog'),
            'server_log_dir': self.get('logging', 'server_log_dir', default='logs/server'),
            'reports_dir': self.get('logging', 'reports_dir', default='logs/reports'),
            'orders_dir': self.get('logging', 'orders_dir', default='logs/orders')
        }
    
    def get_alert_config(self) -> Dict[str, Any]:
        """Get alert configuration with defaults"""
        alerts_section = self.config.get('alerts', {})
        return {
            'telegram': {
                'enabled': alerts_section.get('telegram', {}).get('enabled', False),
                'bot_token': alerts_section.get('telegram', {}).get('bot_token', ''),
                'chat_id': alerts_section.get('telegram', {}).get('chat_id', '')
            },
            'email': {
                'enabled': alerts_section.get('email', {}).get('enabled', False),
                'smtp_server': alerts_section.get('email', {}).get('smtp_server', 'smtp.gmail.com'),
                'smtp_port': alerts_section.get('email', {}).get('smtp_port', 587),
                'username': alerts_section.get('email', {}).get('username', ''),
                'password': alerts_section.get('email', {}).get('password', ''),
                'from': alerts_section.get('email', {}).get('from', ''),
                'to': alerts_section.get('email', {}).get('to', '')
            }
        }


