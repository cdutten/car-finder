#!/usr/bin/env python3
"""Test Telegram notification"""

import os
from dotenv import load_dotenv
import requests

load_dotenv()

bot_token = os.getenv('TELEGRAM_BOT_TOKEN')
chat_id = os.getenv('TELEGRAM_CHAT_ID')

if not bot_token or not chat_id:
    print("❌ Missing TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID in .env")
    exit(1)

print(f"Bot Token: {bot_token[:20]}...")
print(f"Chat ID: {chat_id}")

# Test simple message
test_message = "🚗 Test message from AutoScout24 scraper\n\nThis is a test!"

url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
payload = {
    'chat_id': chat_id,
    'text': test_message,
    'disable_web_page_preview': True
}

print(f"\nSending test message...")
response = requests.post(url, json=payload, timeout=10, verify=False)

print(f"Status Code: {response.status_code}")
print(f"Response: {response.text}")

if response.status_code == 200:
    print("\n✅ Success! Check your Telegram for the message.")
else:
    print(f"\n❌ Failed! Error: {response.json().get('description', 'Unknown error')}")
