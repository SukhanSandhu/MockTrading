"""
Timer Thread - Publishes timer events at specific times
"""
import threading
import time
from datetime import datetime, time as dt_time
from ..core.event_bus import EventBus, EventType


class TimerThread(threading.Thread):
    """
    Long-running thread that publishes timer events
    """
    
    def __init__(self, event_bus: EventBus, check_interval: float = 1.0):
        """
        Initialize timer thread
        
        Args:
            event_bus: Event bus instance
            check_interval: Time between checks (seconds)
        """
        super().__init__(daemon=True, name="TimerThread")
        self.event_bus = event_bus
        self.check_interval = check_interval
        self.running = False
        self.triggered_times = set()  # Track already triggered times
    
    def run(self):
        """Main timer loop"""
        self.running = True
        print("Timer Thread started")
        last_minute = -1  # Track last minute to publish events on minute boundaries
        
        while self.running:
            try:
                current_time = datetime.now()
                current_time_only = current_time.time()
                current_minute = current_time_only.minute
                
                # Publish timer event every minute (on minute boundary)
                # This allows strategies to check their entry/exit times
                if current_minute != last_minute:
                    time_key = f"{current_time_only.hour:02d}:{current_minute:02d}"
                    # Publish timer event for this minute
                    self.event_bus.publish_event(
                        EventType.TIMER_EVENT,
                        {
                            "time": current_time.isoformat(),
                            "trigger_time": time_key,
                            "hour": current_time_only.hour,
                            "minute": current_minute
                        }
                    )
                    last_minute = current_minute
                    if current_minute % 5 == 0:  # Log every 5 minutes to reduce noise
                        print(f"Timer event published: {time_key}")
                
                # Reset triggered times at midnight
                if current_time_only.hour == 0 and current_time_only.minute == 0:
                    self.triggered_times.clear()
                    last_minute = -1
                
                time.sleep(self.check_interval)
            except Exception as e:
                print(f"Error in timer thread: {e}")
                time.sleep(self.check_interval)
    
    def _is_time_match(self, current: dt_time, target: dt_time, tolerance_minutes: int = 1) -> bool:
        """Check if current time matches target time within tolerance"""
        current_minutes = current.hour * 60 + current.minute
        target_minutes = target.hour * 60 + target.minute
        
        return abs(current_minutes - target_minutes) <= tolerance_minutes
    
    def stop(self):
        """Stop the thread"""
        self.running = False
        print("Timer Thread stopped")

