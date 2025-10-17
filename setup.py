#!/usr/bin/env python3

import subprocess
import sys
import os

def install_requirements():
    """Install required packages"""
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        print("✅ All dependencies installed successfully")
    except subprocess.CalledProcessError as e:
        print(f"❌ Error installing dependencies: {e}")
        sys.exit(1)

def setup_environment():
    """Setup environment"""
    if not os.path.exists('config'):
        os.makedirs('config')
    
    if not os.path.exists('.env'):
        with open('.env.example', 'w') as f:
            f.write("""# Solana Staking Bot Configuration
PRIVATE_KEY=your_private_key_here

# Optional: Telegram Alerts
TELEGRAM_BOT_TOKEN=your_telegram_bot_token
TELEGRAM_CHAT_ID=your_telegram_chat_id

# Optional: Discord Alerts
DISCORD_WEBHOOK_URL=your_discord_webhook_url
""")
        print("⚠️  Created .env.example - Please copy to .env and configure")
    
    print("✅ Environment setup completed")

if __name__ == "__main__":
    install_requirements()
    setup_environment()
    print("\n🎉 Setup complete! Please:")
    print("1. Configure your .env file with wallet details")
    print("2. Run: python src/bot.py (for mainnet)")
    print("3. Run: python src/bot.py devnet (for testing)")