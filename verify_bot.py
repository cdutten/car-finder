#!/usr/bin/env python3
"""Verify Telegram bot token"""

import os
from dotenv import load_dotenv
import requests

load_dotenv()

bot_token = os.getenv('TELEGRAM_BOT_TOKEN')

if not bot_token:
    print("❌ Missing TELEGRAM_BOT_TOKEN in .env")
    exit(1)

print(f"Testing bot token: {bot_token[:20]}...\n")

# Test getMe endpoint
url = f"https://api.telegram.org/bot{bot_token}/getMe"
response = requests.get(url, verify=False)

print(f"Status Code: {response.status_code}")
print(f"Response: {response.text}\n")

if response.status_code == 200:
    data = response.json()
    if data.get('ok'):
        bot_info = data['result']
        print("✅ Bot token is VALID!\n")
        print(f"Bot Name: {bot_info.get('first_name')}")
        print(f"Bot Username: @{bot_info.get('username')}")
        print(f"Bot ID: {bot_info.get('id')}")
    else:
        print("❌ Bot token is INVALID!")
elif response.status_code == 401:
    print("❌ Bot token is INVALID or UNAUTHORIZED!")
    print("\n📝 You need to:")
    print("1. Go to @BotFather on Telegram")
    print("2. Send /newbot to create a new bot")
    print("3. Copy the new token")
    print("4. Update TELEGRAM_BOT_TOKEN in .env")
else:
    print(f"❌ Unexpected error: {response.text}")
