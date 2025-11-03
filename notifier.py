#!/usr/bin/env python3
"""
Notification module for sending car finder results
Supports Telegram, Slack, and Email
"""

import os
import logging
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Optional

import requests
import urllib3
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

# Disable SSL warnings
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


def send_telegram(message: str) -> bool:
    """Send message via Telegram bot"""
    bot_token = os.getenv('TELEGRAM_BOT_TOKEN')
    chat_id = os.getenv('TELEGRAM_CHAT_ID')
    
    if not bot_token or not chat_id:
        logger.warning("Telegram credentials not configured")
        return False
    
    try:
        # Split message if too long (Telegram limit is 4096 characters)
        max_length = 4000
        messages = [message[i:i+max_length] for i in range(0, len(message), max_length)]
        
        for msg in messages:
            url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
            payload = {
                'chat_id': chat_id,
                'text': msg,
                'disable_web_page_preview': True
            }
            
            response = requests.post(url, json=payload, timeout=10, verify=False)
            
            if response.status_code != 200:
                logger.error(f"Telegram API error: {response.status_code}")
                logger.error(f"Response: {response.text}")
                return False
            
            response.raise_for_status()
        
        logger.info("Telegram notification sent successfully")
        return True
        
    except Exception as e:
        logger.error(f"Failed to send Telegram notification: {e}")
        if hasattr(e, 'response') and e.response is not None:
            logger.error(f"Response content: {e.response.text}")
        return False


def send_slack(message: str) -> bool:
    """Send message via Slack webhook"""
    webhook_url = os.getenv('SLACK_WEBHOOK_URL')
    
    if not webhook_url:
        logger.warning("Slack webhook URL not configured")
        return False
    
    try:
        # Convert markdown to Slack format
        slack_message = message.replace('**', '*')
        
        payload = {
            'text': slack_message,
            'mrkdwn': True
        }
        
        response = requests.post(webhook_url, json=payload, timeout=10, verify=False)
        response.raise_for_status()
        
        logger.info("Slack notification sent successfully")
        return True
        
    except Exception as e:
        logger.error(f"Failed to send Slack notification: {e}")
        return False


def send_email(message: str) -> bool:
    """Send message via email"""
    email_from = os.getenv('EMAIL_FROM')
    email_to = os.getenv('EMAIL_TO')
    email_password = os.getenv('EMAIL_PASSWORD')
    smtp_server = os.getenv('SMTP_SERVER', 'smtp.gmail.com')
    smtp_port = int(os.getenv('SMTP_PORT', '587'))
    
    if not all([email_from, email_to, email_password]):
        logger.warning("Email credentials not configured")
        return False
    
    try:
        # Create message
        msg = MIMEMultipart('alternative')
        msg['Subject'] = f"🚗 AutoScout24 Car Finder Report"
        msg['From'] = email_from
        msg['To'] = email_to
        
        # Convert markdown to HTML for better email formatting
        html_message = message.replace('\n', '<br>')
        html_message = html_message.replace('**', '<strong>').replace('**', '</strong>')
        
        # Attach both plain text and HTML versions
        text_part = MIMEText(message, 'plain', 'utf-8')
        html_part = MIMEText(f"<html><body><pre>{html_message}</pre></body></html>", 'html', 'utf-8')
        
        msg.attach(text_part)
        msg.attach(html_part)
        
        # Send email
        with smtplib.SMTP(smtp_server, smtp_port) as server:
            server.starttls()
            server.login(email_from, email_password)
            server.send_message(msg)
        
        logger.info("Email notification sent successfully")
        return True
        
    except Exception as e:
        logger.error(f"Failed to send email notification: {e}")
        return False


def send_notification(message: str) -> bool:
    """Send notification via configured channels"""
    success = False
    
    # Try Telegram first (easiest to set up)
    if os.getenv('TELEGRAM_BOT_TOKEN'):
        success = send_telegram(message) or success
    
    # Try Slack
    if os.getenv('SLACK_WEBHOOK_URL'):
        success = send_slack(message) or success
    
    # Try Email
    if os.getenv('EMAIL_FROM'):
        success = send_email(message) or success
    
    if not success:
        logger.warning("No notification channels configured or all failed")
        logger.info("Please configure at least one notification method in .env file")
    
    return success


if __name__ == "__main__":
    # Test notification
    test_message = "🚗 **Test Message**\nThis is a test notification from AutoScout24 Car Finder"
    send_notification(test_message)
