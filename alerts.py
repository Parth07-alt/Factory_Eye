"""
Simple HTTP-based Telegram Alerts
"""

import os
import requests
from dotenv import load_dotenv

load_dotenv()

def send_telegram_alert(message: str) -> bool:
    """
    Sends a formatted message to a Telegram chat via the Bot API.
    Returns True if successful, False if it failed.
    """
    bot_token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")
    
    if not bot_token or not chat_id:
        print("Telegram credentials missing in .env. Alert not sent.")
        return False
    
    # Strip whitespace from credentials
    bot_token = bot_token.strip()
    chat_id = chat_id.strip()
        
    try:
        url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
        
        params = {
            "chat_id": chat_id,
            "text": message,
            "parse_mode": "Markdown"
        }
        
        response = requests.get(url, params=params, timeout=10)
        
        if response.status_code == 200:
            print("Telegram alert sent successfully!")
            return True
        else:
            # Log the actual error from Telegram API
            try:
                error_data = response.json()
                desc = error_data.get("description", "Unknown error")
                print(f"Telegram API error ({response.status_code}): {desc}")
            except Exception:
                print(f"Telegram HTTP error: {response.status_code}")
            return False
    except requests.exceptions.ConnectionError:
        print("Telegram alert failed: No internet connection")
        return False
    except requests.exceptions.Timeout:
        print("Telegram alert failed: Request timed out")
        return False
    except Exception as e:
        print(f"Telegram alert failed: {e}")
        return False
