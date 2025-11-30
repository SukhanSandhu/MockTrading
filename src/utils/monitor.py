"""
Interactive Monitor - Real-time PnL and Position Monitoring
"""
import time
import os
import sys
from datetime import datetime
from typing import Dict, Optional
from ..simulator import XTSSimulator
from ..core import StrategyManager


class InteractiveMonitor:
    """
    Interactive CLI monitor for real-time PnL and positions
    """
    
    def __init__(self, simulator: XTSSimulator, strategy_manager: StrategyManager):
        """
        Initialize monitor
        
        Args:
            simulator: XTS Simulator instance
            strategy_manager: Strategy Manager instance
        """
        self.simulator = simulator
        self.strategy_manager = strategy_manager
        self.running = False
        self.refresh_interval = 2.0  # Refresh every 2 seconds
    
    def clear_screen(self):
        """Clear the screen"""
        os.system('cls' if os.name == 'nt' else 'clear')
    
    def format_pnl(self, pnl: float) -> str:
        """Format PnL with color coding"""
        if pnl > 0:
            return f"\033[92m+{pnl:.2f}\033[0m"  # Green
        elif pnl < 0:
            return f"\033[91m{pnl:.2f}\033[0m"  # Red
        else:
            return f"{pnl:.2f}"
    
    def format_status(self, status: str) -> str:
        """Format status with color"""
        if status == "RUNNING":
            return f"\033[92m{status}\033[0m"  # Green
        elif status == "STOPPED":
            return f"\033[91m{status}\033[0m"  # Red
        else:
            return status
    
    def display_header(self):
        """Display monitor header"""
        print("=" * 100)
        print(f"TRADING SIMULATOR - LIVE MONITOR | {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 100)
        print("Press 'q' to quit, 'r' to refresh, 's' for summary")
        print("-" * 100)
    
    def display_strategies(self):
        """Display strategy status"""
        strategies = self.strategy_manager.get_all_strategies()
        print("\n📊 STRATEGIES")
        print("-" * 100)
        if not strategies:
            print("  No strategies registered")
            return
        
        for strategy_id, strategy in strategies.items():
            status = self.format_status(strategy.status)
            pnl = strategy.get_pnl()
            pnl_str = self.format_pnl(pnl)
            
            print(f"  {strategy_id:30s} | Status: {status:10s} | PnL: {pnl_str:15s}")
    
    def display_positions(self, strategy_id: Optional[str] = None):
        """Display positions"""
        positions = self.simulator.get_positions(strategy_id)
        print("\n💼 POSITIONS")
        print("-" * 100)
        
        if not positions:
            print("  No open positions")
            return
        
        # Group by strategy
        by_strategy = {}
        for pos in positions:
            sid = pos.strategy_id
            if sid not in by_strategy:
                by_strategy[sid] = []
            by_strategy[sid].append(pos)
        
        total_pnl = 0.0
        for sid, pos_list in by_strategy.items():
            strategy_pnl = sum(p.unrealized_pnl + p.realized_pnl for p in pos_list)
            total_pnl += strategy_pnl
            
            print(f"\n  Strategy: {sid}")
            print(f"  {'Symbol':<20s} {'Qty':>8s} {'Avg Price':>12s} {'Current':>12s} {'Unrealized PnL':>15s} {'Realized PnL':>15s}")
            print(f"  {'-'*20} {'-'*8} {'-'*12} {'-'*12} {'-'*15} {'-'*15}")
            
            for pos in pos_list:
                qty_str = f"{pos.quantity:+d}"
                unrealized = self.format_pnl(pos.unrealized_pnl)
                realized = self.format_pnl(pos.realized_pnl)
                
                print(f"  {pos.symbol:<20s} {qty_str:>8s} {pos.average_price:>12.2f} "
                      f"{pos.current_price:>12.2f} {unrealized:>15s} {realized:>15s}")
            
            print(f"  {'Strategy Total PnL:':<20s} {self.format_pnl(strategy_pnl):>15s}")
        
        print(f"\n  {'TOTAL PnL (All Strategies):':<20s} {self.format_pnl(total_pnl):>15s}")
    
    def display_orders(self, strategy_id: Optional[str] = None, limit: int = 10):
        """Display recent orders"""
        if strategy_id:
            orders = self.simulator.order_book.get_orders_by_strategy(strategy_id)
        else:
            orders = self.simulator.order_book.get_all_orders()
        
        # Sort by timestamp (most recent first)
        orders = sorted(orders, key=lambda x: x.timestamp, reverse=True)[:limit]
        
        print("\n📝 RECENT ORDERS (Last 10)")
        print("-" * 100)
        
        if not orders:
            print("  No orders")
            return
        
        print(f"  {'Order ID':<15s} {'Strategy':<20s} {'Symbol':<20s} {'Side':<6s} {'Qty':>6s} "
              f"{'Price':>10s} {'Status':<12s} {'Filled':>10s}")
        print(f"  {'-'*15} {'-'*20} {'-'*20} {'-'*6} {'-'*6} {'-'*10} {'-'*12} {'-'*10}")
        
        for order in orders:
            status_color = ""
            if order.status.value == "FILLED":
                status_color = "\033[92m"  # Green
            elif order.status.value == "PENDING":
                status_color = "\033[93m"  # Yellow
            elif order.status.value == "CANCELLED":
                status_color = "\033[91m"  # Red
            
            status_str = f"{status_color}{order.status.value}\033[0m"
            filled_str = f"{order.filled_quantity}/{order.quantity}"
            
            print(f"  {order.order_id:<15s} {order.strategy_id:<20s} {order.symbol:<20s} "
                  f"{order.side.value:<6s} {order.quantity:>6d} {order.price:>10.2f} "
                  f"{status_str:<20s} {filled_str:>10s}")
    
    def display_summary(self):
        """Display summary statistics"""
        strategies = self.strategy_manager.get_all_strategies()
        positions = self.simulator.get_positions()
        orders = self.simulator.order_book.get_all_orders()
        
        running_strategies = sum(1 for s in strategies.values() if s.status == "RUNNING")
        total_pnl = sum(s.get_pnl() for s in strategies.values())
        
        filled_orders = sum(1 for o in orders if o.status.value == "FILLED")
        pending_orders = sum(1 for o in orders if o.status.value == "PENDING")
        
        print("\n📈 SUMMARY")
        print("-" * 100)
        print(f"  Total Strategies: {len(strategies)}")
        print(f"  Running Strategies: {running_strategies}")
        print(f"  Open Positions: {len(positions)}")
        print(f"  Total Orders: {len(orders)} (Filled: {filled_orders}, Pending: {pending_orders})")
        print(f"  Total PnL: {self.format_pnl(total_pnl)}")
    
    def run(self):
        """Run interactive monitor"""
        self.running = True
        
        try:
            while self.running:
                self.clear_screen()
                self.display_header()
                self.display_strategies()
                self.display_positions()
                self.display_orders()
                self.display_summary()
                
                print("\n" + "=" * 100)
                print("Refreshing in 2 seconds... (Press 'q' to quit, 'r' to refresh now, 's' for summary)")
                
                # Non-blocking input check
                import select
                if sys.platform == 'win32':
                    import msvcrt
                else:
                    msvcrt = None
                
                start_time = time.time()
                while time.time() - start_time < self.refresh_interval:
                    if sys.platform == 'win32':
                        if msvcrt.kbhit():
                            key = msvcrt.getch().decode('utf-8').lower()
                            if key == 'q':
                                self.running = False
                                return
                            elif key == 'r':
                                break
                            elif key == 's':
                                self.clear_screen()
                                self.display_header()
                                self.display_summary()
                                input("\nPress Enter to continue...")
                                break
                    else:
                        # Unix/Linux - use select
                        if select.select([sys.stdin], [], [], 0.1)[0]:
                            key = sys.stdin.read(1).lower()
                            if key == 'q':
                                self.running = False
                                return
                            elif key == 'r':
                                break
                            elif key == 's':
                                self.clear_screen()
                                self.display_header()
                                self.display_summary()
                                input("\nPress Enter to continue...")
                                break
                    
                    time.sleep(0.1)
                
        except KeyboardInterrupt:
            self.running = False
        except Exception as e:
            print(f"\nError in monitor: {e}")
            self.running = False
    
    def run_simple(self):
        """Run simple monitor (for platforms without advanced input)"""
        self.running = True
        
        try:
            while self.running:
                self.clear_screen()
                self.display_header()
                self.display_strategies()
                self.display_positions()
                self.display_orders()
                self.display_summary()
                
                print("\n" + "=" * 100)
                print("Press Enter to refresh, or type 'q'/'quit'/'exit' and press Enter to return to main menu")
                print("=" * 100)
                
                # Get user input (this will wait for Enter)
                try:
                    user_input = input("> ").strip().lower()
                    if user_input in ['q', 'quit', 'exit']:
                        self.running = False
                        print("\nMonitor stopped. Returning to main menu...")
                        time.sleep(0.5)
                        return
                    # If just Enter (empty input), continue to refresh
                except (EOFError, KeyboardInterrupt):
                    # If Ctrl+C or EOF, exit gracefully
                    self.running = False
                    print("\n\nMonitor stopped. Returning to main menu...")
                    time.sleep(0.5)
                    return
                
        except Exception as e:
            self.running = False
            print(f"\n\nMonitor error: {e}")
            print("Returning to main menu...")
            time.sleep(1)

