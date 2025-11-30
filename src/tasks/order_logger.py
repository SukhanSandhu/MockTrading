"""
Order Logger - Logs orders to file when they are placed or filled
"""
import threading
from pathlib import Path
from datetime import datetime
from typing import Optional
from ..simulator import Order
from ..core.event_bus import EventBus, Event, EventType


class OrderLogger:
    """
    Logs orders to file when events occur
    """
    
    def __init__(self, orders_dir: str = "logs/orders"):
        """
        Initialize order logger
        
        Args:
            orders_dir: Directory to save order logs
        """
        self.orders_dir = Path(orders_dir)
        self.orders_dir.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
    
    def log_order(self, order: Order, action: str = "PLACED"):
        """
        Log an order to file
        
        Args:
            order: Order object
            action: Action type (PLACED, FILLED, etc.)
        """
        timestamp = datetime.now().strftime("%Y%m%d")
        log_file = self.orders_dir / f"orders_{timestamp}.log"
        
        with self._lock:
            with open(log_file, 'a') as f:
                f.write(f"\n[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {action}\n")
                f.write(f"  Order ID: {order.order_id}\n")
                f.write(f"  Strategy: {order.strategy_id}\n")
                f.write(f"  Symbol: {order.symbol}\n")
                f.write(f"  Side: {order.side.value}\n")
                f.write(f"  Quantity: {order.quantity}\n")
                f.write(f"  Price: {order.price:.2f}\n")
                f.write(f"  Status: {order.status.value}\n")
                f.write(f"  Filled: {order.filled_quantity}/{order.quantity}\n")
                if order.average_price > 0:
                    f.write(f"  Avg Fill Price: {order.average_price:.2f}\n")
                f.write("\n")


class OrderLoggingHandler:
    """
    Event handler that logs orders when they are placed or filled
    """
    
    def __init__(self, order_logger: OrderLogger, order_book):
        """
        Initialize order logging handler
        
        Args:
            order_logger: OrderLogger instance
            order_book: Order book to get order details
        """
        self.order_logger = order_logger
        self.order_book = order_book
    
    def handle_order_placed(self, event: Event):
        """Handle ORDER_PLACED event"""
        order_id = event.data.get("order_id")
        if order_id:
            order = self.order_book.get_order(order_id)
            if order:
                self.order_logger.log_order(order, "PLACED")
    
    def handle_order_filled(self, event: Event):
        """Handle ORDER_FILLED event"""
        order_id = event.data.get("order_id")
        if order_id:
            order = self.order_book.get_order(order_id)
            if order:
                self.order_logger.log_order(order, "FILLED")


