"""
PnL Calculation Thread - Continuously calculates PnL for all positions
"""
import threading
import time
from ..simulator import XTSSimulator


class PnLCalculationThread(threading.Thread):
    """
    Long-running thread that continuously calculates PnL
    """
    
    def __init__(self, simulator: XTSSimulator, calculation_interval: float = 1.0):
        """
        Initialize PnL calculation thread
        
        Args:
            simulator: XTS Simulator instance
            calculation_interval: Time between calculations (seconds)
        """
        super().__init__(daemon=True, name="PnLCalculationThread")
        self.simulator = simulator
        self.calculation_interval = calculation_interval
        self.running = False
    
    def run(self):
        """Main calculation loop"""
        self.running = True
        print("PnL Calculation Thread started")
        
        while self.running:
            try:
                # Update PnL for all positions
                positions = self.simulator.position_manager.get_all_positions()
                
                for position in positions:
                    current_price = self.simulator.get_market_data(position.symbol)
                    if current_price:
                        self.simulator.position_manager.update_price(
                            position.symbol, 
                            current_price
                        )
                
                time.sleep(self.calculation_interval)
            except Exception as e:
                print(f"Error in PnL calculation thread: {e}")
                time.sleep(self.calculation_interval)
    
    def stop(self):
        """Stop the thread"""
        self.running = False
        print("PnL Calculation Thread stopped")

