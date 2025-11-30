"""
Report Generation Thread - Continuously generates reports
"""
import threading
import time
from datetime import datetime
from pathlib import Path
from ..simulator import XTSSimulator


class ReportGenerationThread(threading.Thread):
    """
    Long-running thread that continuously generates reports
    """
    
    def __init__(self, simulator: XTSSimulator, report_interval: float = 60.0,
                 reports_dir: str = "logs/reports", orders_dir: str = "logs/orders"):
        """
        Initialize report generation thread
        
        Args:
            simulator: XTS Simulator instance
            report_interval: Time between reports (seconds)
            reports_dir: Directory to save reports
            orders_dir: Directory to save order logs
        """
        super().__init__(daemon=True, name="ReportGenerationThread")
        self.simulator = simulator
        self.report_interval = report_interval
        self.reports_dir = Path(reports_dir)
        self.orders_dir = Path(orders_dir)
        self.reports_dir.mkdir(parents=True, exist_ok=True)
        self.orders_dir.mkdir(parents=True, exist_ok=True)
        self.running = False
    
    def run(self):
        """Main report generation loop"""
        self.running = True
        print("Report Generation Thread started")
        
        while self.running:
            try:
                self._generate_report()
                time.sleep(self.report_interval)
            except Exception as e:
                print(f"Error in report generation thread: {e}")
                time.sleep(self.report_interval)
    
    def _generate_report(self):
        """Generate a report"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_file = self.reports_dir / f"report_{timestamp}.txt"
        
        # Also save orders to separate file
        orders_file = self.orders_dir / f"orders_{timestamp}.txt"
        
        with open(report_file, 'w') as f:
            f.write(f"Trading Report - {datetime.now()}\n")
            f.write("=" * 80 + "\n\n")
            
            # Orders
            orders = self.simulator.order_book.get_all_orders()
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
            positions = self.simulator.position_manager.get_all_positions()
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
            orders = self.simulator.order_book.get_all_orders()
            for order in orders:
                f.write(f"Order ID: {order.order_id}\n")
                f.write(f"  Strategy: {order.strategy_id}\n")
                f.write(f"  Symbol: {order.symbol}\n")
                f.write(f"  Side: {order.side.value}\n")
                f.write(f"  Quantity: {order.quantity}\n")
                f.write(f"  Price: {order.price:.2f}\n")
                f.write(f"  Status: {order.status.value}\n")
                f.write(f"  Filled: {order.filled_quantity}/{order.quantity}\n")
                f.write(f"  Timestamp: {order.timestamp}\n")
                f.write("\n")
        
        print(f"Report generated: {report_file}")
        print(f"Orders log saved: {orders_file}")
    
    def stop(self):
        """Stop the thread"""
        self.running = False
        print("Report Generation Thread stopped")

