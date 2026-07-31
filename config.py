import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "your_bot_token_here")
WEBAPP_URL = os.getenv("WEBAPP_URL", "https://your-domain.com")
PAYMENT_TOKEN = os.getenv("PAYMENT_TOKEN", "")

BOT_TOKEN = os.getenv("BOT_TOKEN", "your_bot_token_here")
WEBAPP_URL = os.getenv("WEBAPP_URL", "https://your-domain.com")
PAYMENT_TOKEN = os.getenv("PAYMENT_TOKEN", "")
