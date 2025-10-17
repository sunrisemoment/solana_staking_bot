import requests
import os
from dotenv import load_dotenv

load_dotenv()

class AlertSystem:
    def __init__(self, config):
        self.config = config
        self.telegram_token = os.getenv('TELEGRAM_BOT_TOKEN')
        self.telegram_chat_id = os.getenv('TELEGRAM_CHAT_ID')
        self.discord_webhook = os.getenv('DISCORD_WEBHOOK_URL')
    
    def send_alert(self, message, level="INFO"):
        """Send alert through configured channels"""
        formatted_message = f"🚨 Solana Staking Bot - {level}\n{message}"
        
        print(f"ALERT: {formatted_message}")
        
        # Send Telegram alert
        if self.config.get('alert_telegram_enabled') and self.telegram_token and self.telegram_chat_id:
            self._send_telegram_alert(formatted_message)
        
        # Send Discord alert
        if self.config.get('alert_discord_enabled') and self.discord_webhook:
            self._send_discord_alert(formatted_message, level)
    
    def _send_telegram_alert(self, message):
        """Send alert via Telegram"""
        try:
            url = f"https://api.telegram.org/bot{self.telegram_token}/sendMessage"
            payload = {
                'chat_id': self.telegram_chat_id,
                'text': message,
                'parse_mode': 'HTML'
            }
            response = requests.post(url, json=payload, timeout=10)
            response.raise_for_status()
        except Exception as e:
            print(f"Failed to send Telegram alert: {e}")
    
    def _send_discord_alert(self, message, level):
        """Send alert via Discord"""
        try:
            color = {
                "INFO": 3447003,      # Blue
                "WARNING": 16776960,  # Yellow
                "ERROR": 15158332     # Red
            }.get(level, 3447003)
            
            payload = {
                "embeds": [{
                    "title": f"Solana Staking Bot - {level}",
                    "description": message,
                    "color": color
                }]
            }
            response = requests.post(self.discord_webhook, json=payload, timeout=10)
            response.raise_for_status()
        except Exception as e:
            print(f"Failed to send Discord alert: {e}")