"""
Main Entry Point - Interactive Trading Strategy Simulator
"""
import sys
import time
import signal
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.core import EventBus, StrategyManager, CommandHandler, EventType
from src.simulator import XTSSimulator
from src.strategies import StraddleSellerStrategy, MeanReversionStrategy
from src.data import DataLoader
from src.utils import ConfigLoader, StrategyLogger, ServerLogger
from src.utils.alert_service import AlertService
from src.utils.monitor import InteractiveMonitor
from src.tasks import (
    OrderExecutionThread,
    PnLCalculationThread,
    MarketDataFeedThread,
    ReportGenerationThread,
    TimerThread
)


class TradingSimulator:
    """
    Main trading simulator application with interactive commands
    """
    
    def __init__(self, config_file: str = "config.yaml"):
        """
        Initialize simulator
        
        Args:
            config_file: Path to configuration file
        """
        # Load configuration
        self.config_loader = ConfigLoader(config_file)
        
        # Get configurations
        self.simulator_config = self.config_loader.get_simulator_config()
        self.data_config = self.config_loader.get_data_config()
        self.logging_config = self.config_loader.get_logging_config()
        self.alert_config = self.config_loader.get_alert_config()
        
        # Initialize logging
        self.server_logger = ServerLogger(self.logging_config['server_log_dir'])
        self.strategy_loggers = {}  # Will be created per strategy
        
        # Initialize alert service
        self.alert_service = AlertService(self.alert_config) if self.alert_config else None
        if self.alert_service and (self.alert_service.telegram_enabled or self.alert_service.email_enabled):
            self.server_logger.info("Alert service initialized")
        else:
            self.server_logger.info("Alert service disabled (not configured)")
        
        # Initialize core components
        self.event_bus = EventBus()
        self.simulator = XTSSimulator(
            self.event_bus,
            slippage_bps=self.simulator_config['slippage_bps'],
            orders_dir=self.logging_config['orders_dir']
        )
        self.strategy_manager = StrategyManager(
            self.event_bus,
            pool_size=self.simulator_config['strategy_pool_size']
        )
        self.command_handler = CommandHandler(self.event_bus, self.strategy_manager)
        
        # Subscribe to ORDER_FILLED events for alerts
        if self.alert_service:
            self.event_bus.subscribe(EventType.ORDER_FILLED, self._on_order_filled_alert)
        
        # Task threads
        self.task_threads = []
        
        # Data
        self.data_loader = None
        self.market_data = None
        
        # Running flag
        self.running = False
        
        self.server_logger.info("Trading Simulator initialized")
    
    def initialize(self):
        """Initialize data and components"""
        self.server_logger.info("Initializing Trading Simulator...")
        
        try:
            # Load data
            self.data_loader = DataLoader(
                contract_file=self.data_config['contract_file'],
                market_data_file=self.data_config['market_data_file']
            )
            self.data_loader.load_contracts()
            self.market_data = self.data_loader.load_market_data()
            token_mapping = self.data_loader.build_token_mapping()
            
            # Initialize task threads
            order_exec_thread = OrderExecutionThread(self.simulator)
            pnl_thread = PnLCalculationThread(self.simulator)
            market_feed_thread = MarketDataFeedThread(
                self.simulator,
                self.event_bus,
                self.market_data,
                feed_speed=self.simulator_config['feed_speed'],
                strategy_manager=self.strategy_manager
            )
            market_feed_thread.set_token_mapping(token_mapping)
            report_thread = ReportGenerationThread(
                self.simulator,
                report_interval=self.simulator_config['report_interval'],
                reports_dir=self.logging_config['reports_dir'],
                orders_dir=self.logging_config['orders_dir']
            )
            timer_thread = TimerThread(self.event_bus)
            
            self.task_threads = [
                order_exec_thread,
                pnl_thread,
                market_feed_thread,
                report_thread,
                timer_thread
            ]
            
            self.server_logger.info("Initialization complete!")
            return True
        except Exception as e:
            self.server_logger.error(f"Initialization failed: {e}")
            return False
    
    def create_strategy(self, strategy_type: str, strategy_id: str, config_block: str = "production"):
        """
        Create and register a strategy
        
        Args:
            strategy_type: 'straddle_seller' or 'mean_reversion'
            strategy_id: Unique strategy ID
            config_block: Configuration block to use ('production' or 'testing')
        """
        try:
            # Get strategy config
            strategy_config = self.config_loader.get_strategy_config(strategy_type, config_block)
            
            # Create logger for strategy
            if strategy_id not in self.strategy_loggers:
                logger = StrategyLogger(strategy_id, self.logging_config['strategy_log_dir'])
                self.strategy_loggers[strategy_id] = logger
            else:
                logger = self.strategy_loggers[strategy_id]
            
            # Create strategy instance
            if strategy_type == "straddle_seller":
                strategy = StraddleSellerStrategy(
                    strategy_id=strategy_id,
                    simulator=self.simulator,
                    event_bus=self.event_bus,
                    config=strategy_config,
                    logger=logger,
                    alert_service=self.alert_service,
                    data_loader=self.data_loader
                )
            elif strategy_type == "mean_reversion":
                strategy = MeanReversionStrategy(
                    strategy_id=strategy_id,
                    simulator=self.simulator,
                    event_bus=self.event_bus,
                    config=strategy_config,
                    logger=logger,
                    alert_service=self.alert_service
                )
            else:
                self.server_logger.error(f"Unknown strategy type: {strategy_type}")
                return False
            
            # Register strategy
            self.strategy_manager.register_strategy(strategy)
            self.server_logger.info(f"Strategy created: {strategy_id} ({strategy_type}, config: {config_block})")
            logger.info(f"Strategy created with config block: {config_block}")
            logger.info(f"Configuration: {strategy_config}")
            return True
        except Exception as e:
            self.server_logger.error(f"Failed to create strategy: {e}")
            return False
    
    def start(self):
        """Start the simulator"""
        if self.running:
            self.server_logger.warning("Simulator is already running")
            return
        
        self.server_logger.info("Starting Trading Simulator...")
        self.running = True
        
        # Start task threads
        for thread in self.task_threads:
            thread.start()
            time.sleep(0.1)
        
        self.server_logger.info("All threads started!")
    
    def stop(self):
        """Stop the simulator"""
        if not self.running:
            return
        
        self.server_logger.info("Stopping simulator...")
        self.running = False
        
        # Stop all strategies
        self.strategy_manager.shutdown()
        
        # Stop task threads
        for thread in self.task_threads:
            if hasattr(thread, 'stop'):
                thread.stop()
        
        time.sleep(2)
        self.server_logger.info("Simulator stopped!")
    
    def run_command(self, command: str, **kwargs):
        """Run a command"""
        return self.command_handler.handle_command(command, **kwargs)
    
    def _on_order_filled_alert(self, event):
        """Handle ORDER_FILLED event to send alerts"""
        if not self.alert_service:
            return
        
        data = event.data
        strategy_id = data.get('strategy_id')
        symbol = data.get('symbol')
        side = data.get('side')
        quantity = data.get('quantity')
        price = data.get('price')
        order_id = data.get('order_id')
        
        # Get strategy to calculate PnL
        strategy = self.strategy_manager.get_strategy(strategy_id)
        pnl = strategy.get_pnl() if strategy else None
        
        # Send alert
        self.alert_service.send_trade_alert(
            alert_type="ORDER_FILLED",
            strategy_id=strategy_id,
            symbol=symbol,
            side=side,
            quantity=quantity,
            price=price,
            order_id=order_id,
            pnl=pnl
        )


def print_help():
    """Print help message"""
    print("""
Available Commands:
  help                          - Show this help message
  start                         - Start the simulator
  stop                          - Stop the simulator
  status                        - Show simulator status
  create <type> <id> [config]   - Create strategy (type: straddle_seller|mean_reversion, config: production|testing)
  start_strategy <id>          - Start a strategy
  stop_strategy <id>            - Stop a strategy
  list_strategies               - List all strategies
  positions [strategy_id]       - Show positions
  orders [strategy_id]          - Show orders
  pnl [strategy_id]             - Show PnL
  square_off [strategy_id]      - Square off positions
  publish_market <sym> <price>  - Manually publish market data (for testing)
  generate_report               - Manually generate report and order logs
  monitor                       - Open interactive live monitor (PnL, positions, orders)
  exit                          - Exit the simulator
""")


def main():
    """Main interactive loop"""
    print("=" * 60)
    print("Trading Strategy Simulator")
    print("=" * 60)
    print("Type 'help' for available commands")
    print()
    
    # Create simulator
    simulator = TradingSimulator()
    
    # Initialize
    if not simulator.initialize():
        print("Failed to initialize simulator. Exiting.")
        return
    
    # Signal handler
    def signal_handler(sig, frame):
        print("\nShutting down...")
        simulator.stop()
        sys.exit(0)
    
    signal.signal(signal.SIGINT, signal_handler)
    
    # Interactive loop
    try:
        while True:
            try:
                command = input("\n> ").strip().split()
                if not command:
                    continue
                
                cmd = command[0].lower()
                
                if cmd == "help":
                    print_help()
                
                elif cmd == "start":
                    simulator.start()
                    print("Simulator started!")
                
                elif cmd == "stop":
                    simulator.stop()
                    print("Simulator stopped!")
                
                elif cmd == "status":
                    strategies = simulator.strategy_manager.get_all_strategies()
                    print(f"\nSimulator Status:")
                    print(f"  Running: {simulator.running}")
                    print(f"  Strategies: {len(strategies)}")
                    for sid, s in strategies.items():
                        print(f"    {sid}: {s.status}")
                
                elif cmd == "create":
                    if len(command) < 3:
                        print("Usage: create <type> <id> [config_block]")
                        print("  type: straddle_seller or mean_reversion")
                        print("  id: unique strategy ID")
                        print("  config_block: production (default) or testing")
                        continue
                    
                    strategy_type = command[1]
                    strategy_id = command[2]
                    config_block = command[3] if len(command) > 3 else "production"
                    
                    if simulator.create_strategy(strategy_type, strategy_id, config_block):
                        print(f"Strategy created: {strategy_id}")
                    else:
                        print(f"Failed to create strategy: {strategy_id}")
                
                elif cmd == "start_strategy":
                    if len(command) < 2:
                        print("Usage: start_strategy <strategy_id>")
                        continue
                    
                    result = simulator.run_command("START_STRATEGY", strategy_id=command[1])
                    print(result.get('message', result))
                
                elif cmd == "stop_strategy":
                    if len(command) < 2:
                        print("Usage: stop_strategy <strategy_id>")
                        continue
                    
                    result = simulator.run_command("STOP_STRATEGY", strategy_id=command[1])
                    print(result.get('message', result))
                
                elif cmd == "list_strategies":
                    strategies = simulator.strategy_manager.get_all_strategies()
                    if strategies:
                        print("\nRegistered Strategies:")
                        for sid, s in strategies.items():
                            print(f"  {sid}: {s.status}")
                    else:
                        print("No strategies registered")
                
                elif cmd == "positions":
                    strategy_id = command[1] if len(command) > 1 else None
                    result = simulator.run_command("GET_POSITIONS", strategy_id=strategy_id)
                    if result['status'] == 'success':
                        positions = result.get('positions', [])
                        if positions:
                            print(f"\nPositions ({len(positions)}):")
                            for pos in positions:
                                print(f"  {pos['symbol']}: {pos['quantity']} @ {pos['average_price']:.2f}, "
                                      f"PnL: {pos['unrealized_pnl']:.2f}")
                        else:
                            print("No positions")
                    else:
                        print(result.get('message', 'Error'))
                
                elif cmd == "orders":
                    strategy_id = command[1] if len(command) > 1 else None
                    result = simulator.run_command("GET_ORDERS", strategy_id=strategy_id)
                    if result['status'] == 'success':
                        orders = result.get('orders', [])
                        if orders:
                            print(f"\nOrders ({len(orders)}):")
                            for order in orders[:10]:  # Show first 10
                                print(f"  {order['order_id']}: {order['side']} {order['quantity']} "
                                      f"{order['symbol']} @ {order['price']:.2f} - {order['status']}")
                        else:
                            print("No orders")
                    else:
                        print(result.get('message', 'Error'))
                
                elif cmd == "pnl":
                    strategy_id = command[1] if len(command) > 1 else None
                    result = simulator.run_command("GET_PNL", strategy_id=strategy_id)
                    if result['status'] == 'success':
                        if strategy_id:
                            print(f"PnL for {strategy_id}: {result.get('pnl', 0):.2f}")
                        else:
                            print(f"Total PnL: {result.get('total_pnl', 0):.2f}")
                    else:
                        print(result.get('message', 'Error'))
                
                elif cmd == "square_off":
                    strategy_id = command[1] if len(command) > 1 else None
                    result = simulator.run_command("SQUARE_OFF_ALL", strategy_id=strategy_id)
                    if result['status'] == 'success':
                        print(f"Square off complete. Positions closed: {result.get('positions_closed', 0)}")
                    else:
                        print(result.get('message', 'Error'))
                
                elif cmd == "publish_market":
                    if len(command) < 3:
                        print("Usage: publish_market <symbol> <price>")
                        print("  Example: publish_market NIFTY 50000")
                        continue
                    symbol = command[1]
                    try:
                        price = float(command[2])
                        result = simulator.run_command("PUBLISH_MARKET_DATA", symbol=symbol, price=price)
                        print(result.get('message', result))
                    except ValueError:
                        print("Error: Price must be a number")
                
                elif cmd == "generate_report":
                    result = simulator.run_command("GENERATE_REPORT")
                    if result['status'] == 'success':
                        print(result.get('message', result))
                        print(f"  Orders: {result.get('orders_count', 0)}, Positions: {result.get('positions_count', 0)}")
                    else:
                        print(result.get('message', 'Error'))
                
                elif cmd == "monitor":
                    if not simulator.running:
                        print("Error: Simulator must be started first. Use 'start' command.")
                        continue
                    
                    print("\nOpening interactive monitor...")
                    print("Type 'q' or 'quit' and press Enter to exit monitor")
                    time.sleep(1)
                    
                    monitor = InteractiveMonitor(simulator.simulator, simulator.strategy_manager)
                    try:
                        monitor.run_simple()  # Use simple version for better compatibility
                    except Exception as e:
                        print(f"Monitor error: {e}")
                        print("Returning to main menu...")
                
                elif cmd == "exit":
                    simulator.stop()
                    print("Goodbye!")
                    break
                
                else:
                    print(f"Unknown command: {cmd}. Type 'help' for available commands.")
            
            except KeyboardInterrupt:
                # Check if we're in monitor mode - if so, let monitor handle it
                # Otherwise, this is a main menu interrupt
                print("\n\nShutting down...")
                simulator.stop()
                break
            except Exception as e:
                print(f"Error: {e}")
                simulator.server_logger.error(f"Command error: {e}")
    
    finally:
        simulator.stop()


if __name__ == "__main__":
    main()
