import asyncio
import sys
sys.path.insert(0, '.')

from config import BOT_TOKEN, WEBAPP_URL
from game_engine import DurakGame, GameMode
from websocket_server import room_manager

print("=" * 50)
print("CONFIG CHECK")
print("=" * 50)
print(f"Token: {BOT_TOKEN[:10]}... (length: {len(BOT_TOKEN)})")
print(f"WEBAPP_URL: {WEBAPP_URL}")

print("\n" + "=" * 50)
print("GAME ENGINE CHECK")
print("=" * 50)
game = DurakGame("test", GameMode.PODKIDNOY)
game.add_player(1, "Test", "🤠")
game.add_bot("Bot1", "🤖", 0.5)
game.start_game()
print(f"Game started: {game.phase.value}")
print(f"Players: {len(game.players)}")
print(f"Trump: {game.trump_suit}")

print("\n" + "=" * 50)
print("WEBSOCKET SERVER CHECK")
print("=" * 50)
room_id = room_manager.create_room(1, "TestHost", "podkidnoy", 4)
print(f"Room created: {room_id}")

print("\n" + "=" * 50)
print("BOT IMPORT CHECK")
print("=" * 50)
from aiogram import Bot
bot = Bot(token=BOT_TOKEN)
print(f"Bot instance created OK")

print("\n" + "=" * 50)
print("ALL CHECKS PASSED!")
print("=" * 50)
