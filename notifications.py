"""
Notifications via Twilio WhatsApp API.
"""

import os
from twilio.rest import Client
from dotenv import load_dotenv

load_dotenv()

def send_whatsapp_alert(observation_data: dict) -> bool:
    """
    Sends a WhatsApp message using Twilio Sandbox if the observation is critical.
    Returns True if sent successfully, False otherwise.
    """
    if observation_data.get("severity") != "Critical":
        return False
        
    account_sid = os.getenv("TWILIO_ACCOUNT_SID")
    auth_token = os.getenv("TWILIO_AUTH_TOKEN")
    from_number = os.getenv("TWILIO_WHATSAPP_FROM")
    to_number = os.getenv("TWILIO_WHATSAPP_TO")
    
    if not all([account_sid, auth_token, from_number, to_number]):
        print("Twilio credentials missing. Cannot send WhatsApp alert.")
        return False
        
    try:
        client = Client(account_sid, auth_token)
        
        # Build the message
        message_body = (
            f"🚨 *CRITICAL SAFETY ALERT* 🚨\n"
            f"*Dept:* {observation_data.get('department', 'Unknown')}\n"
            f"*Hazard:* {observation_data.get('hazard_type', 'Unknown')}\n"
            f"*Reported By:* {observation_data.get('reporter', 'Unknown')}\n"
            f"*Description:* {observation_data.get('description', '')}"
        )
        
        message = client.messages.create(
            from_=from_number,
            body=message_body,
            to=to_number
        )
        print(f"WhatsApp alert sent successfully! SID: {message.sid}")
        return True
    except Exception as e:
        print(f"Failed to send WhatsApp alert: {e}")
        return False
