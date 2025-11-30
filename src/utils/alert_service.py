"""
Alert Service - Sends trade alerts via Telegram and Email
"""
import smtplib
import requests
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Optional, Dict
from datetime import datetime
import logging


class AlertService:
    """
    Service for sending trade alerts via Telegram and Email
    """
    
    def __init__(self, config: Dict):
        """
        Initialize alert service
        
        Args:
            config: Configuration dictionary with alert settings
        """
        self.config = config
        self.telegram_enabled = config.get('telegram', {}).get('enabled', False)
        self.email_enabled = config.get('email', {}).get('enabled', False)
        
        # Telegram settings
        if self.telegram_enabled:
            self.telegram_bot_token = config.get('telegram', {}).get('bot_token', '')
            self.telegram_chat_id = config.get('telegram', {}).get('chat_id', '')
            if not self.telegram_bot_token or not self.telegram_chat_id:
                self.telegram_enabled = False
                logging.warning("Telegram enabled but bot_token or chat_id not provided")
        
        # Email settings
        if self.email_enabled:
            self.email_smtp_server = config.get('email', {}).get('smtp_server', 'smtp.gmail.com')
            self.email_smtp_port = config.get('email', {}).get('smtp_port', 587)
            self.email_username = config.get('email', {}).get('username', '')
            self.email_password = config.get('email', {}).get('password', '')
            self.email_to = config.get('email', {}).get('to', '')
            self.email_from = config.get('email', {}).get('from', self.email_username)
            if not self.email_username or not self.email_password or not self.email_to:
                self.email_enabled = False
                logging.warning("Email enabled but credentials not provided")
        
        self.logger = logging.getLogger(__name__)
    
    def send_telegram_message(self, message: str) -> bool:
        """
        Send message via Telegram
        
        Args:
            message: Message to send
            
        Returns:
            True if sent successfully, False otherwise
        """
        if not self.telegram_enabled:
            return False
        
        try:
            url = f"https://api.telegram.org/bot{self.telegram_bot_token}/sendMessage"
            payload = {
                "chat_id": self.telegram_chat_id,
                "text": message,
                "parse_mode": "HTML"
            }
            response = requests.post(url, json=payload, timeout=10)
            response.raise_for_status()
            self.logger.info("Telegram alert sent successfully")
            return True
        except Exception as e:
            self.logger.error(f"Failed to send Telegram alert: {e}")
            return False
    
    def send_email(self, subject: str, message: str) -> bool:
        """
        Send email alert
        
        Args:
            subject: Email subject
            message: Email body
            
        Returns:
            True if sent successfully, False otherwise
        """
        if not self.email_enabled:
            return False
        
        try:
            msg = MIMEMultipart()
            msg['From'] = self.email_from
            msg['To'] = self.email_to
            msg['Subject'] = subject
            
            msg.attach(MIMEText(message, 'html'))
            
            server = smtplib.SMTP(self.email_smtp_server, self.email_smtp_port)
            server.starttls()
            server.login(self.email_username, self.email_password)
            server.send_message(msg)
            server.quit()
            
            self.logger.info("Email alert sent successfully")
            return True
        except Exception as e:
            self.logger.error(f"Failed to send email alert: {e}")
            return False
    
    def send_trade_alert(self, alert_type: str, strategy_id: str, symbol: str, 
                        side: str, quantity: int, price: float, 
                        order_id: Optional[str] = None, pnl: Optional[float] = None,
                        additional_info: Optional[str] = None):
        """
        Send trade alert (both Telegram and Email)
        
        Args:
            alert_type: Type of alert (ENTRY, EXIT, STOP_LOSS, TARGET, etc.)
            strategy_id: Strategy ID
            symbol: Symbol
            side: BUY or SELL
            quantity: Quantity
            price: Price
            order_id: Optional order ID
            pnl: Optional PnL
            additional_info: Optional additional information
        """
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        # Format message
        emoji_map = {
            "ENTRY": "📈",
            "EXIT": "📉",
            "STOP_LOSS": "🛑",
            "TARGET": "🎯",
            "ORDER_PLACED": "📝",
            "ORDER_FILLED": "✅"
        }
        emoji = emoji_map.get(alert_type, "🔔")
        
        message = f"""
{emoji} <b>{alert_type}</b> Alert
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Strategy: {strategy_id}
Symbol: {symbol}
Side: {side}
Quantity: {quantity}
Price: {price:.2f}
"""
        
        if order_id:
            message += f"Order ID: {order_id}\n"
        
        if pnl is not None:
            pnl_emoji = "💰" if pnl >= 0 else "📉"
            message += f"{pnl_emoji} PnL: {pnl:.2f}\n"
        
        if additional_info:
            message += f"Info: {additional_info}\n"
        
        message += f"Time: {timestamp}\n"
        message += "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
        
        # Send via Telegram
        if self.telegram_enabled:
            self.send_telegram_message(message)
        
        # Send via Email
        if self.email_enabled:
            subject = f"{emoji} {alert_type} - {strategy_id} - {symbol}"
            html_message = message.replace('\n', '<br>').replace('<b>', '<strong>').replace('</b>', '</strong>')
            self.send_email(subject, html_message)
    
    def send_position_alert(self, strategy_id: str, positions: list, total_pnl: float):
        """
        Send position summary alert
        
        Args:
            strategy_id: Strategy ID
            positions: List of positions
            total_pnl: Total PnL
        """
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        message = f"""
📊 <b>Position Summary</b>
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Strategy: {strategy_id}
Open Positions: {len(positions)}
"""
        
        for pos in positions:
            message += f"\n{pos.get('symbol', 'N/A')}: {pos.get('quantity', 0)} @ {pos.get('average_price', 0):.2f}"
            if pos.get('unrealized_pnl') is not None:
                message += f" | PnL: {pos.get('unrealized_pnl', 0):.2f}"
        
        pnl_emoji = "💰" if total_pnl >= 0 else "📉"
        message += f"\n\n{pnl_emoji} Total PnL: {total_pnl:.2f}"
        message += f"\nTime: {timestamp}"
        message += "\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
        
        if self.telegram_enabled:
            self.send_telegram_message(message)
        
        if self.email_enabled:
            subject = f"📊 Position Summary - {strategy_id}"
            html_message = message.replace('\n', '<br>').replace('<b>', '<strong>').replace('</b>', '</strong>')
            self.send_email(subject, html_message)

