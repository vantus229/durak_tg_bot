import config
print("Token loaded:", config.BOT_TOKEN[:10] + "..." if len(config.BOT_TOKEN) > 15 else "NOT LOADED")
print("WEBAPP_URL:", config.WEBAPP_URL)
print("OK - config reads .env correctly")
