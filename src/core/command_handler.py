"""
Command Handler - Routes commands to appropriate handlers
"""
from typing import Dict, Callable, Any
from ..core.event_bus import EventBus, EventType


class CommandHandler:
    """
    Handles commands and routes them to appropriate handlers
    """
    
    def __init__(self, event_bus: EventBus, strategy_manager):
        """
        Initialize command handler
        
        Args:
            event_bus: Event bus instance
            strategy_manager: Strategy manager instance
        """
        self.event_bus = event_bus
        self.strategy_manager = strategy_manager
        self.command_handlers: Dict[str, Callable] = {
            "START_STRATEGY": self._handle_start_strategy,
            "STOP_STRATEGY": self._handle_stop_strategy,
            "GET_POSITIONS": self._handle_get_positions,
            "GET_ORDERS": self._handle_get_orders,
            "GET_PNL": self._handle_get_pnl,
            "SQUARE_OFF_ALL": self._handle_square_off_all,
            "GET_STRATEGY_STATUS": self._handle_get_strategy_status,
            "PUBLISH_MARKET_DATA": self._handle_publish_market_data,
            "GENERATE_REPORT": self._handle_generate_report,
        }
    
    def handle_command(self, command: str, **kwargs) -> Dict[str, Any]:
        """
        Handle a command
        
        Args:
            command: Command name
            **kwargs: Command arguments
            
        Returns:
            Response dictionary
        """
        handler = self.command_handlers.get(command.upper())
        if handler:
            try:
                return handler(**kwargs)
            except Exception as e:
                return {"status": "error", "message": str(e)}
        else:
            return {"status": "error", "message": f"Unknown command: {command}"}
    
    def _handle_start_strategy(self, strategy_id: str, **kwargs) -> Dict[str, Any]:
        """Handle START_STRATEGY command"""
        # Publish USER_COMMAND event
        self.event_bus.publish_event(
            EventType.USER_COMMAND,
            {
                "command": "START_STRATEGY",
                "strategy_id": strategy_id
            }
        )
        return {"status": "success", "message": f"Start command sent for strategy {strategy_id}"}
    
    def _handle_stop_strategy(self, strategy_id: str, **kwargs) -> Dict[str, Any]:
        """Handle STOP_STRATEGY command"""
        # Publish USER_COMMAND event
        self.event_bus.publish_event(
            EventType.USER_COMMAND,
            {
                "command": "STOP_STRATEGY",
                "strategy_id": strategy_id
            }
        )
        return {"status": "success", "message": f"Stop command sent for strategy {strategy_id}"}
    
    def _handle_get_positions(self, strategy_id: str = None, **kwargs) -> Dict[str, Any]:
        """Handle GET_POSITIONS command"""
        from ..simulator import XTSSimulator
        # Need to get simulator from strategy manager
        strategies = self.strategy_manager.get_all_strategies()
        if strategies:
            simulator = list(strategies.values())[0].simulator
            positions = simulator.get_positions(strategy_id)
            return {
                "status": "success",
                "positions": [
                    {
                        "strategy_id": p.strategy_id,
                        "symbol": p.symbol,
                        "quantity": p.quantity,
                        "average_price": p.average_price,
                        "current_price": p.current_price,
                        "unrealized_pnl": p.unrealized_pnl,
                        "realized_pnl": p.realized_pnl
                    }
                    for p in positions
                ]
            }
        return {"status": "error", "message": "No strategies available"}
    
    def _handle_get_orders(self, strategy_id: str = None, **kwargs) -> Dict[str, Any]:
        """Handle GET_ORDERS command"""
        from ..simulator import XTSSimulator
        strategies = self.strategy_manager.get_all_strategies()
        if strategies:
            simulator = list(strategies.values())[0].simulator
            if strategy_id:
                orders = simulator.order_book.get_orders_by_strategy(strategy_id)
            else:
                orders = simulator.order_book.get_all_orders()
            return {
                "status": "success",
                "orders": [
                    {
                        "order_id": o.order_id,
                        "strategy_id": o.strategy_id,
                        "symbol": o.symbol,
                        "side": o.side.value,
                        "quantity": o.quantity,
                        "price": o.price,
                        "status": o.status.value,
                        "filled_quantity": o.filled_quantity
                    }
                    for o in orders
                ]
            }
        return {"status": "error", "message": "No strategies available"}
    
    def _handle_get_pnl(self, strategy_id: str = None, **kwargs) -> Dict[str, Any]:
        """Handle GET_PNL command"""
        if strategy_id:
            strategy = self.strategy_manager.get_strategy(strategy_id)
            if strategy:
                pnl = strategy.get_pnl()
                return {"status": "success", "strategy_id": strategy_id, "pnl": pnl}
            return {"status": "error", "message": f"Strategy {strategy_id} not found"}
        else:
            # Total PnL for all strategies
            total_pnl = 0.0
            strategies = self.strategy_manager.get_all_strategies()
            for strategy in strategies.values():
                total_pnl += strategy.get_pnl()
            return {"status": "success", "total_pnl": total_pnl}
    
    def _handle_square_off_all(self, strategy_id: str = None, **kwargs) -> Dict[str, Any]:
        """Handle SQUARE_OFF_ALL command"""
        from ..simulator import XTSSimulator
        strategies = self.strategy_manager.get_all_strategies()
        if strategies:
            simulator = list(strategies.values())[0].simulator
            count = simulator.square_off_all(strategy_id)
            return {"status": "success", "positions_closed": count}
        return {"status": "error", "message": "No strategies available"}
    
    def _handle_publish_market_data(self, symbol: str, price: float, **kwargs) -> Dict[str, Any]:
        """Handle PUBLISH_MARKET_DATA command - manually publish market data for testing"""
        from ..core.event_bus import EventType
        from datetime import datetime
        
        self.event_bus.publish_event(
            EventType.MARKET_TICK,
            {
                "symbol": symbol,
                "price": price,
                "timestamp": datetime.now().isoformat()
            }
        )
        return {"status": "success", "message": f"Published market data: {symbol} @ {price}"}
    
    def _handle_generate_report(self, **kwargs) -> Dict[str, Any]:
        """Handle GENERATE_REPORT command - manually trigger report generation"""
        from ..simulator import XTSSimulator
        from datetime import datetime
        from pathlib import Path
        
        # Get simulator from strategy manager
        strategies = self.strategy_manager.get_all_strategies()
        if not strategies:
            return {"status": "error", "message": "No strategies available"}
        
        simulator = list(strategies.values())[0].simulator
        
        # Get logging config (we'll need to pass this or get it another way)
        # For now, use default paths
        reports_dir = Path("logs/reports")
        orders_dir = Path("logs/orders")
        reports_dir.mkdir(parents=True, exist_ok=True)
        orders_dir.mkdir(parents=True, exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_file = reports_dir / f"report_{timestamp}.txt"
        orders_file = orders_dir / f"orders_{timestamp}.txt"
        
        # Generate report
        with open(report_file, 'w') as f:
            f.write(f"Trading Report - {datetime.now()}\n")
            f.write("=" * 80 + "\n\n")
            
            # Orders
            orders = simulator.order_book.get_all_orders()
            f.write(f"ORDERS (Total: {len(orders)}):\n")
            f.write("-" * 80 + "\n")
            if orders:
                for order in orders:
                    f.write(f"Order ID: {order.order_id}\n")
                    f.write(f"  Strategy: {order.strategy_id}\n")
                    f.write(f"  Symbol: {order.symbol}\n")
                    f.write(f"  Side: {order.side.value}\n")
                    f.write(f"  Quantity: {order.quantity}\n")
                    f.write(f"  Price: {order.price:.2f}\n")
                    f.write(f"  Order Type: {order.order_type}\n")
                    f.write(f"  Status: {order.status.value}\n")
                    f.write(f"  Filled: {order.filled_quantity}/{order.quantity}\n")
                    f.write(f"  Avg Fill Price: {order.average_price:.2f}\n")
                    f.write(f"  Timestamp: {order.timestamp}\n")
                    if order.stop_loss:
                        f.write(f"  Stop Loss: {order.stop_loss:.2f}\n")
                    if order.target:
                        f.write(f"  Target: {order.target:.2f}\n")
                    f.write("\n")
            else:
                f.write("No orders found.\n\n")
            
            # Positions
            positions = simulator.position_manager.get_all_positions()
            f.write(f"\nPOSITIONS (Total: {len(positions)}):\n")
            f.write("-" * 80 + "\n")
            if positions:
                total_pnl = 0.0
                for pos in positions:
                    f.write(f"Strategy: {pos.strategy_id}\n")
                    f.write(f"  Symbol: {pos.symbol}\n")
                    f.write(f"  Quantity: {pos.quantity}\n")
                    f.write(f"  Avg Price: {pos.average_price:.2f}\n")
                    f.write(f"  Current Price: {pos.current_price:.2f}\n")
                    f.write(f"  Unrealized PnL: {pos.unrealized_pnl:.2f}\n")
                    f.write(f"  Realized PnL: {pos.realized_pnl:.2f}\n")
                    f.write(f"  Total PnL: {pos.unrealized_pnl + pos.realized_pnl:.2f}\n")
                    f.write(f"  Margin Used: {pos.margin_used:.2f}\n")
                    f.write(f"  Timestamp: {pos.timestamp}\n")
                    f.write(f"  Last Updated: {pos.last_updated}\n")
                    f.write("\n")
                    total_pnl += pos.unrealized_pnl + pos.realized_pnl
                
                f.write(f"\nTotal PnL (All Positions): {total_pnl:.2f}\n")
            else:
                f.write("No positions found.\n\n")
            
            # Summary by Strategy
            f.write(f"\nSUMMARY BY STRATEGY:\n")
            f.write("-" * 80 + "\n")
            strategy_positions = {}
            for pos in positions:
                if pos.strategy_id not in strategy_positions:
                    strategy_positions[pos.strategy_id] = []
                strategy_positions[pos.strategy_id].append(pos)
            
            for strategy_id, pos_list in strategy_positions.items():
                strategy_pnl = sum(p.unrealized_pnl + p.realized_pnl for p in pos_list)
                f.write(f"{strategy_id}:\n")
                f.write(f"  Positions: {len(pos_list)}\n")
                f.write(f"  Total PnL: {strategy_pnl:.2f}\n")
                f.write("\n")
        
        # Save orders separately
        with open(orders_file, 'w') as f:
            f.write(f"Orders Log - {datetime.now()}\n")
            f.write("=" * 80 + "\n\n")
            orders = simulator.order_book.get_all_orders()
            if orders:
                for order in orders:
                    f.write(f"Order ID: {order.order_id}\n")
                    f.write(f"  Strategy: {order.strategy_id}\n")
                    f.write(f"  Symbol: {order.symbol}\n")
                    f.write(f"  Side: {order.side.value}\n")
                    f.write(f"  Quantity: {order.quantity}\n")
                    f.write(f"  Price: {order.price:.2f}\n")
                    f.write(f"  Order Type: {order.order_type}\n")
                    f.write(f"  Status: {order.status.value}\n")
                    f.write(f"  Filled: {order.filled_quantity}/{order.quantity}\n")
                    f.write(f"  Avg Fill Price: {order.average_price:.2f}\n")
                    f.write(f"  Timestamp: {order.timestamp}\n")
                    if order.stop_loss:
                        f.write(f"  Stop Loss: {order.stop_loss:.2f}\n")
                    if order.target:
                        f.write(f"  Target: {order.target:.2f}\n")
                    f.write("\n")
            else:
                f.write("No orders found.\n")
        
        return {
            "status": "success",
            "message": f"Report generated: {report_file}, Orders log: {orders_file}",
            "orders_count": len(orders),
            "positions_count": len(positions)
        }
    
    def _handle_get_strategy_status(self, strategy_id: str = None, **kwargs) -> Dict[str, Any]:
        """Handle GET_STRATEGY_STATUS command"""
        if strategy_id:
            strategy = self.strategy_manager.get_strategy(strategy_id)
            if strategy:
                return {
                    "status": "success",
                    "strategy_id": strategy_id,
                    "status": strategy.status,
                    "start_time": strategy.start_time.isoformat() if strategy.start_time else None,
                    "stop_time": strategy.stop_time.isoformat() if strategy.stop_time else None
                }
            return {"status": "error", "message": f"Strategy {strategy_id} not found"}
        else:
            # Status of all strategies
            strategies = self.strategy_manager.get_all_strategies()
            return {
                "status": "success",
                "strategies": {
                    sid: {
                        "status": s.status,
                        "start_time": s.start_time.isoformat() if s.start_time else None,
                        "stop_time": s.stop_time.isoformat() if s.stop_time else None
                    }
                    for sid, s in strategies.items()
                }
            }

