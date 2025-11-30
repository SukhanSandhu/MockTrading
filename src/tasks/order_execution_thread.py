"""
Order Execution Thread - Continuously monitors and executes orders
"""
import threading
import time
from typing import Optional
from ..simulator import XTSSimulator


class OrderExecutionThread(threading.Thread):
    """
    Long-running thread that continuously executes pending orders
    """
    
    def __init__(self, simulator: XTSSimulator, execution_interval: float = 0.1):
        """
        Initialize order execution thread
        
        Args:
            simulator: XTS Simulator instance
            execution_interval: Time between execution checks (seconds)
        """
        super().__init__(daemon=True, name="OrderExecutionThread")
        self.simulator = simulator
        self.execution_interval = execution_interval
        self.running = False
    
    def run(self):
        """Main execution loop"""
        self.running = True
        print("Order Execution Thread started")
        
        while self.running:
            try:
                # Get all pending orders
                pending_orders = self.simulator.order_book.get_pending_orders()
                
                # Execute each pending order
                for order in pending_orders:
                    # Check if we have market data
                    current_price = self.simulator.get_market_data(order.symbol)
                    if not current_price:
                        # If no market data, use order price for execution (for testing/simulation)
                        # In real scenario, this would wait for market data
                        current_price = order.price
                        # Update market data with order price for this symbol
                        self.simulator.update_market_data(order.symbol, current_price)
                    
                    # Execute order
                    self.simulator.execute_order(order.order_id)
                
                time.sleep(self.execution_interval)
            except Exception as e:
                print(f"Error in order execution thread: {e}")
                time.sleep(self.execution_interval)
    
    def stop(self):
        """Stop the thread"""
        self.running = False
        print("Order Execution Thread stopped")

