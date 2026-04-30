"""
Notifier utility to send push notifications to Discord.
"""
import os
import requests
import logging

logger = logging.getLogger("Notifier")

def send_discord_message(message: str) -> bool:
    """
    Sends a message to the configured Discord Webhook URL.
    Returns True if successful, False otherwise.
    """
    webhook_url = os.getenv("DISCORD_WEBHOOK_URL")
    
    if not webhook_url or "your_discord" in webhook_url:
        logger.debug("Discord webhook not configured. Skipping notification.")
        return False

    try:
        data = {
            "content": message,
            "username": "Quant Agent Bot",
            "avatar_url": "https://cdn-icons-png.flaticon.com/512/4712/4712035.png"
        }
        response = requests.post(webhook_url, json=data, timeout=5)
        response.raise_for_status()
        logger.info("Discord notification sent successfully.")
        return True
    except Exception as e:
        logger.error(f"Failed to send Discord notification: {e}")
        return False
