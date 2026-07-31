import asyncio
import logging
import json
import time
import os
from aiohttp import web
from aiogram import Bot, Dispatcher, types, F
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo, LabeledPrice
from aiogram.filters import Command
from aiogram.enums import ParseMode

from config import BOT_TOKEN, WEBAPP_URL, PAYMENT_TOKEN
from game_engine import DurakGame, GameMode
from websocket_server import room_manager, GameRoom
import logging
import json
import time
from aiohttp import web
from aiogram import Bot, Dispatcher, types, F
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo, LabeledPrice
from aiogram.filters import Command
from aiogram.enums import ParseMode

from config import BOT_TOKEN, WEBAPP_URL, PAYMENT_TOKEN
from game_engine import DurakGame, GameMode
from websocket_server import room_manager, GameRoom

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

bot = Bot(token=BOT_TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher()

# ============== USER DATA ==============
# In production, use database
user_data: dict[int, dict] = {}

STARS_PRICES = {
    "premium_day": 10,      # 10 stars for 1 day premium
    "premium_week": 50,     # 50 stars for 1 week
    "premium_month": 150,   # 150 stars for 1 month
    "coins_100": 5,         # 5 stars for 100 coins
    "coins_500": 20,        # 20 stars for 500 coins
    "coins_1000": 35,       # 35 stars for 1000 coins
    "remove_ads": 100,      # 100 stars forever
}

# ============== USER HELPERS ==============
def get_user(user_id: int) -> dict:
    if user_id not in user_data:
        user_data[user_id] = {
            "coins": 100,           # Free coins
            "stars": 0,             # Telegram Stars balance
            "premium_until": 0,     # Timestamp
            "games_played": 0,
            "games_won": 0,
            "rating": 1000,
            "has_ads_removed": False,
            "daily_bonus_last": 0,
            "achievements": [],
        }
    return user_data[user_id]

def is_premium(user_id: int) -> bool:
    u = get_user(user_id)
    return u["premium_until"] > time.time() or u["has_ads_removed"]

def add_coins(user_id: int, amount: int):
    get_user(user_id)["coins"] += amount

def spend_coins(user_id: int, amount: int) -> bool:
    u = get_user(user_id)
    if u["coins"] >= amount:
        u["coins"] -= amount
        return True
    return False

def award_game_result(user_id: int, won: bool):
    u = get_user(user_id)
    u["games_played"] += 1
    if won:
        u["games_won"] += 1
        u["rating"] += 25
        u["coins"] += 50  # Win bonus
    else:
        u["rating"] = max(0, u["rating"] - 10)
        u["coins"] += 10  # Participation

# ============== COMMANDS ==============

@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    args = message.text.split() if message.text else []
    if len(args) > 1 and args[1].startswith("invite_"):
        room_id = args[1].replace("invite_", "")
        await join_room_by_id(message, room_id)
        return
    
    user = get_user(message.from_user.id)
    is_prem = is_premium(message.from_user.id)
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎮 Играть с ботами", callback_data="play_bots")],
        [InlineKeyboardButton(text="👥 Онлайн игра", callback_data="play_online")],
        [InlineKeyboardButton(text="⭐ Магазин", callback_data="shop")],
        [InlineKeyboardButton(text="👤 Профиль", callback_data="profile")],
        [InlineKeyboardButton(text="📖 Правила", callback_data="rules")],
    ])
    
    prem_badge = "⭐ PREMIUM активен!\n" if is_prem else ""
    
    welcome_text = f"""
<b>🃏 Дурак Premium</b>

{prem_badge}💰 Монет: <b>{user['coins']}</b>
🏆 Рейтинг: <b>{user['rating']}</b>
🎮 Игр: {user['games_played']} | ✅ Побед: {user['games_won']}

<b>Режимы:</b>
• 🆓 <b>Бесплатно</b> — играй с ботами без ограничений
• 👥 <b>Онлайн</b> — играй с друзьями (требует монеты)
• ⭐ <b>Премиум</b> — без рекламы, бонусы, эксклюзивные аватарки

<i>Нажми "🎮 Играть" или "⭐ Магазин"!</i>
"""
    await message.answer(welcome_text, reply_markup=keyboard)

@dp.callback_query(F.data == "shop")
async def show_shop(callback: types.CallbackQuery):
    user = get_user(callback.from_user.id)
    is_prem = is_premium(callback.from_user.id)
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"⭐ Премиум на 1 день — {STARS_PRICES['premium_day']} Stars", callback_data="buy_premium_day")],
        [InlineKeyboardButton(text=f"⭐ Премиум на неделю — {STARS_PRICES['premium_week']} Stars", callback_data="buy_premium_week")],
        [InlineKeyboardButton(text=f"⭐ Премиум на месяц — {STARS_PRICES['premium_month']} Stars", callback_data="buy_premium_month")],
        [InlineKeyboardButton(text=f"💰 100 монет — {STARS_PRICES['coins_100']} Stars", callback_data="buy_coins_100")],
        [InlineKeyboardButton(text=f"💰 500 монет — {STARS_PRICES['coins_500']} Stars", callback_data="buy_coins_500")],
        [InlineKeyboardButton(text=f"💰 1000 монет — {STARS_PRICES['coins_1000']} Stars", callback_data="buy_coins_1000")],
        [InlineKeyboardButton(text="🎁 Ежедневный бонус", callback_data="daily_bonus")],
        [InlineKeyboardButton(text="🔙 Назад", callback_data="back_main")],
    ])
    
    prem_status = "✅ Активна" if is_prem else "❌ Не активна"
    await callback.message.edit_text(
        f"<b>⭐ Магазин</b>\n\n"
        f"💰 Монет: <b>{user['coins']}</b>\n"
        f"🏆 Рейтинг: <b>{user['rating']}</b>\n"
        f"⭐ Премиум: {prem_status}\n\n"
        f"<i>Покупки через Telegram Stars</i>",
        reply_markup=keyboard
    )
    await callback.answer()

@dp.callback_query(F.data == "daily_bonus")
async def daily_bonus(callback: types.CallbackQuery):
    user = get_user(callback.from_user.id)
    now = int(time.time())
    day_seconds = 24 * 3600
    
    if now - user["daily_bonus_last"] < day_seconds:
        remaining = day_seconds - (now - user["daily_bonus_last"])
        hours = remaining // 3600
        mins = (remaining % 3600) // 60
        await callback.answer(f"⏳ Следующий бонус через {hours}ч {mins}м", show_alert=True)
        return
    
    bonus = 50 if is_premium(callback.from_user.id) else 25
    user["coins"] += bonus
    user["daily_bonus_last"] = now
    
    await callback.message.edit_text(
        f"<b>🎁 Ежедневный бонус получен!</b>\n\n"
        f"+{bonus} монет!\n"
        f"💰 Всего: {user['coins']}\n\n"
        f"<i>Заходи завтра за ещё одним бонусом!</i>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔙 В магазин", callback_data="shop")]
        ])
    )
    await callback.answer(f"+{bonus} монет!")

# ============== STARS PAYMENTS ==============

@dp.callback_query(F.data.startswith("buy_"))
async def process_buy(callback: types.CallbackQuery):
    item = callback.data.replace("buy_", "")
    user_id = callback.from_user.id
    
    prices = {
        "premium_day": ("⭐ Премиум на 1 день", STARS_PRICES["premium_day"]),
        "premium_week": ("⭐ Премиум на неделю", STARS_PRICES["premium_week"]),
        "premium_month": ("⭐ Премиум на месяц", STARS_PRICES["premium_month"]),
        "coins_100": ("💰 100 монет", STARS_PRICES["coins_100"]),
        "coins_500": ("💰 500 монет", STARS_PRICES["coins_500"]),
        "coins_1000": ("💰 1000 монет", STARS_PRICES["coins_1000"]),
    }
    
    if item not in prices:
        await callback.answer("❌ Товар не найден", show_alert=True)
        return
    
    title, amount = prices[item]
    
    # Create invoice for Telegram Stars
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(
            text=f"⭐ Оплатить {amount} Stars",
            pay=True
        )],
        [InlineKeyboardButton(text="❌ Отмена", callback_data="shop")]
    ])
    
    await bot.send_invoice(
        chat_id=user_id,
        title=title,
        description=f"Покупка {title} в Дураке Premium",
        payload=item,
        provider_token="",  # Empty for Stars
        currency="XTR",  # Telegram Stars
        prices=[LabeledPrice(label=title, amount=amount)],
        reply_markup=keyboard
    )
    
    await callback.answer("💳 Отправлен счёт на оплату")

@dp.pre_checkout_query()
async def precheckout(query: types.PreCheckoutQuery):
    await bot.answer_pre_checkout_query(query.id, ok=True)

@dp.message(F.successful_payment)
async def process_payment(message: types.Message):
    payment = message.successful_payment
    item = payment.invoice_payload
    user = get_user(message.from_user.id)
    
    logger.info(f"Payment received: {item} from user {message.from_user.id}")
    
    if item == "premium_day":
        user["premium_until"] = max(user["premium_until"], int(time.time())) + 24 * 3600
    elif item == "premium_week":
        user["premium_until"] = max(user["premium_until"], int(time.time())) + 7 * 24 * 3600
    elif item == "premium_month":
        user["premium_until"] = max(user["premium_until"], int(time.time())) + 30 * 24 * 3600
    elif item == "coins_100":
        user["coins"] += 100
    elif item == "coins_500":
        user["coins"] += 500
    elif item == "coins_1000":
        user["coins"] += 1000
    
    await message.answer(
        f"<b>✅ Покупка успешна!</b>\n\n"
        f"Товар: {item}\n"
        f"Стоимость: {payment.total_amount} Stars\n\n"
        f"Спасибо за поддержку! ⭐",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🎮 Играть", callback_data="play_bots")],
            [InlineKeyboardButton(text="⭐ Магазин", callback_data="shop")]
        ])
    )

# ============== GAME MODES ==============

@dp.callback_query(F.data == "play_bots")
async def play_bots(callback: types.CallbackQuery):
    user = callback.from_user
    webapp_url = f"{WEBAPP_URL}/index.html?user={user.id}&name={user.first_name or 'Игрок'}&avatar=🤠&mode=bots"
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎯 Подкидной", web_app=WebAppInfo(url=webapp_url + "&game_mode=podkidnoy"))],
        [InlineKeyboardButton(text="🔄 Переводной", web_app=WebAppInfo(url=webapp_url + "&game_mode=perevodnoy"))],
        [InlineKeyboardButton(text="🔙 Назад", callback_data="back_main")]
    ])
    
    await callback.message.edit_text(
        "<b>🤖 Игра с ботами</b> (БЕСПЛАТНО)\n\n"
        "Тренируйся с умными ботами.\n"
        "Выбери режим:",
        reply_markup=keyboard
    )
    await callback.answer()

@dp.callback_query(F.data == "play_online")
async def play_online(callback: types.CallbackQuery):
    user = get_user(callback.from_user.id)
    
    # Online costs 10 coins per game
    if not is_premium(callback.from_user.id) and user["coins"] < 10:
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="⭐ Купить монеты", callback_data="shop")],
            [InlineKeyboardButton(text="🎁 Ежедневный бонус", callback_data="daily_bonus")],
        ])
        await callback.message.edit_text(
            "<b>😕 Недостаточно монет</b>\n\n"
            "Онлайн-игра стоит 10 монет.\n"
            f"У тебя: {user['coins']} монет\n\n"
            "Получи бесплатный бонус или купи монеты!",
            reply_markup=keyboard
        )
        await callback.answer()
        return
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➕ Создать комнату", callback_data="create_room")],
        [InlineKeyboardButton(text="🔍 Найти комнату", callback_data="find_room")],
        [InlineKeyboardButton(text="🔙 Назад", callback_data="back_main")]
    ])
    
    cost_text = "" if is_premium(callback.from_user.id) else "(Стоимость: 10 монет)"
    await callback.message.edit_text(
        f"<b>👥 Онлайн-игра</b> {cost_text}\n\n"
        "Создай комнату и пригласи друзей!",
        reply_markup=keyboard
    )
    await callback.answer()

async def join_room_by_id(message: types.Message, room_id: str):
    room = room_manager.get_room(room_id)
    if not room:
        await message.answer("❌ Комната не найдена.")
        return
    
    user = message.from_user
    webapp_url = f"{WEBAPP_URL}/index.html?room={room_id}&user={user.id}&name={user.first_name or 'Игрок'}&avatar=🤠&mode=online"
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎮 Войти", web_app=WebAppInfo(url=webapp_url))]
    ])
    await message.answer(
        f"<b>🚪 Комната {room_id[:20]}...</b>\n"
        f"Игроков: {len(room.players)}/{room.max_players}\n"
        f"Режим: {room.mode}",
        reply_markup=keyboard
    )

@dp.callback_query(F.data == "create_room")
async def create_room_menu(callback: types.CallbackQuery):
    user = callback.from_user
    user_data_obj = get_user(user.id)
    
    # Deduct coins if not premium
    if not is_premium(user.id):
        if user_data_obj["coins"] < 10:
            await callback.answer("😕 Недостаточно монет!", show_alert=True)
            return
        user_data_obj["coins"] -= 10
    
    room_id = room_manager.create_room(user.id, user.first_name or "Игрок", "podkidnoy", 4)
    room = room_manager.get_room(room_id)
    room_manager.join_room(user.id, room_id)
    
    # Add user as player
    room.add_player(user.id, user.first_name or "Игрок", "🤠", None)
    
    bot_info = await bot.me()
    invite_link = f"https://t.me/{bot_info.username}?start=invite_{room_id}"
    webapp_url = f"{WEBAPP_URL}/index.html?room={room_id}&user={user.id}&name={user.first_name or 'Игрок'}&avatar=🤠&mode=online"
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎮 Войти", web_app=WebAppInfo(url=webapp_url))],
        [InlineKeyboardButton(text="📤 Пригласить", url=f"https://t.me/share/url?url={invite_link}&text=🃏 Присоединяйся к игре в Дурака!")],
    ])
    
    await callback.message.edit_text(
        f"<b>🏠 Комната создана!</b>\n\n"
        f"ID: <code>{room_id}</code>\n"
        f"💰 Монет осталось: {user_data_obj['coins']}\n\n"
        f"Отправь ссылку другу или жди, пока кто-то зайдёт.",
        reply_markup=keyboard
    )
    await callback.answer()

@dp.callback_query(F.data == "find_room")
async def find_room(callback: types.CallbackQuery):
    rooms = room_manager.list_public_rooms()
    if not rooms:
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="➕ Создать свою", callback_data="create_room")]
        ])
        await callback.message.edit_text("😕 Нет открытых комнат.", reply_markup=keyboard)
        await callback.answer()
        return
    
    buttons = []
    for r in rooms[:5]:
        webapp_url = f"{WEBAPP_URL}/index.html?room={r['room_id']}&mode=online"
        buttons.append([InlineKeyboardButton(
            text=f"{r['host']} | {r['players']}/{r['max']} | {r['mode']}",
            web_app=WebAppInfo(url=webapp_url)
        )])
    buttons.append([InlineKeyboardButton(text="🔄 Обновить", callback_data="find_room")])
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=buttons)
    await callback.message.edit_text("<b>🔍 Комнаты:</b>", reply_markup=keyboard)
    await callback.answer()

@dp.callback_query(F.data == "profile")
async def show_profile(callback: types.CallbackQuery):
    user = get_user(callback.from_user.id)
    is_prem = is_premium(callback.from_user.id)
    winrate = round(user["games_won"] / max(1, user["games_played"]) * 100, 1)
    prem_text = "✅ Активна" if is_prem else "❌ Не активна"
    
    await callback.message.edit_text(
        f"<b>👤 Профиль</b>\n\n"
        f"💰 Монет: <b>{user['coins']}</b>\n"
        f"⭐ Премиум: {prem_text}\n"
        f"🏆 Рейтинг: <b>{user['rating']}</b>\n"
        f"🎮 Игр: {user['games_played']}\n"
        f"✅ Побед: {user['games_won']}\n"
        f"📊 Винрейт: {winrate}%\n",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="⭐ Магазин", callback_data="shop")],
            [InlineKeyboardButton(text="🔙 Назад", callback_data="back_main")]
        ])
    )
    await callback.answer()

@dp.callback_query(F.data == "rules")
async def show_rules(callback: types.CallbackQuery):
    await callback.message.answer(
        "<b>📖 Правила</b>\n\n"
        "<b>🎯 Подкидной:</b>\n"
        "• Атакуй → Защищайся → Подкидывай\n"
        "• Макс 6 карт на столе\n"
        "• Козыри бьют любую карту\n\n"
        "<b>🔄 Переводной:</b>\n"
        "• Можно переводить атаку следующему\n"
        "• Перевод картой того же достоинства\n\n"
        "<b>💰 Экономика:</b>\n"
        "• Бесплатно: игра с ботами\n"
        "• Онлайн: 10 монет за игру\n"
        "• Премиум: онлайн бесплатно + бонусы"
    )
    await callback.answer()

@dp.callback_query(F.data == "back_main")
async def back_main(callback: types.CallbackQuery):
    await cmd_start(callback.message)
    await callback.answer()

# ============== WEBSOCKET ==============

async def websocket_handler(request):
    ws = web.WebSocketResponse(heartbeat=30.0, autoping=True)
    await ws.prepare(request)
    
    user_id = None
    room_id = None
    
    try:
        async for msg in ws:
            if msg.type == web.WSMsgType.TEXT:
                data = json.loads(msg.data)
                action = data.get("action")
                
                if action == "auth":
                    user_id = data.get("user_id")
                    room_id = data.get("room_id")
                    name = data.get("name", "Игрок")
                    avatar = data.get("avatar", "🤠")
                    
                    room = room_manager.get_room(room_id)
                    if not room:
                        await ws.send_str(json.dumps({"type": "error", "message": "Комната не найдена"}))
                        continue
                    
                    # Update player websocket
                    if user_id in room.players:
                        room.players[user_id]["ws"] = ws
                    else:
                        joined = room.add_player(user_id, name, avatar, ws)
                        if not joined:
                            room.add_spectator(user_id, ws)
                    
                    room_manager.join_room(user_id, room_id)
                    await ws.send_str(json.dumps({"type": "joined", "room": room.get_state()}))
                    await room.broadcast({"type": "player_joined", "player": {"user_id": user_id, "name": name, "avatar": avatar}}, exclude=user_id)
                
                elif action == "ready":
                    room = room_manager.get_room(room_id)
                    if room and user_id:
                        room.set_ready(user_id, data.get("ready", False))
                        await room.broadcast({"type": "room_update", "room": room.get_state()})
                        if room.all_ready():
                            await start_multiplayer_game(room)
                
                elif action == "chat":
                    room = room_manager.get_room(room_id)
                    if room and user_id:
                        chat_msg = {
                            "type": "chat",
                            "from": room.players.get(user_id, {}).get("name", "???"),
                            "avatar": room.players.get(user_id, {}).get("avatar", "🤠"),
                            "text": data.get("text", "")[:200],
                            "time": int(time.time())
                        }
                        room.chat_history.append(chat_msg)
                        await room.broadcast(chat_msg)
                
                elif action == "game_action":
                    room = room_manager.get_room(room_id)
                    if room and room.game_engine and user_id:
                        await handle_game_action(room, user_id, data)
                
                elif action == "ping":
                    await ws.send_str(json.dumps({"type": "pong", "time": time.time()}))
    
    except Exception as e:
        logger.error(f"WS error: {e}")
    finally:
        if user_id:
            room_manager.leave_all(user_id)
            if room_id:
                room = room_manager.get_room(room_id)
                if room:
                    await room.broadcast({"type": "player_left", "user_id": user_id})
    
    return ws

async def start_multiplayer_game(room):
    from game_engine import DurakGame, GameMode
    room.status = "playing"
    mode = GameMode.PODKIDNOY if room.mode == "podkidnoy" else GameMode.PEREVODNOY
    room.game_engine = DurakGame(room.room_id, mode)
    
    for uid, p in room.players.items():
        room.game_engine.add_player(uid, p["name"], p["avatar"])
    
    # Fill with bots
    bot_names = [("Антон", "🤖", 0.3), ("Вика", "👾", 0.5), ("Семен", "🎃", 0.7), ("Оля", "🤡", 0.4)]
    while len(room.game_engine.players) < 4:
        name, avatar, skill = bot_names[len(room.game_engine.players) - len(room.players)]
        room.game_engine.add_bot(name, avatar, skill)
    
    room.game_engine.start_game()
    
    for uid, p in room.players.items():
        state = room.game_engine.get_game_state(p["idx"])
        state["type"] = "game_started"
        await p["ws"].send_str(json.dumps(state))
    
    asyncio.create_task(turn_timer_loop(room))

async def turn_timer_loop(room):
    while room.status == "playing" and room.game_engine and room.game_engine.phase.value == "playing":
        await asyncio.sleep(1)
        if not room.game_engine:
            break
        elapsed = time.time() - room.game_engine.turn_start_time
        remaining = max(0, room.game_engine.turn_timeout - int(elapsed))
        await room.broadcast({"type": "timer_tick", "remaining": remaining})
        
        if remaining <= 0:
            current = room.game_engine.current_player_idx
            player = room.game_engine.players[current]
            if not player.is_human:
                result = room.game_engine.bot_turn()
                if result:
                    await room.broadcast({"type": "bot_action", "player_idx": current, "action": result})
                    for uid, p in room.players.items():
                        state = room.game_engine.get_game_state(p["idx"])
                        state["type"] = "game_state"
                        await p["ws"].send_str(json.dumps(state))

async def handle_game_action(room, user_id, data):
    engine = room.game_engine
    if not engine:
        return
    
    player_idx = None
    for i, p in enumerate(engine.players):
        if p.user_id == user_id:
            player_idx = i
            break
    
    if player_idx is None:
        return
    
    action_type = data.get("game_action")
    card_idx = data.get("card_idx", 0)
    result = None
    
    if action_type == "attack":
        success, msg = engine.attack(player_idx, card_idx)
        result = {"success": success, "message": msg, "action": "attack"}
    elif action_type == "defend":
        success, msg = engine.defend(player_idx, card_idx)
        result = {"success": success, "message": msg, "action": "defend"}
    elif action_type == "transfer":
        success, msg = engine.transfer(player_idx, card_idx)
        result = {"success": success, "message": msg, "action": "transfer"}
    elif action_type == "take":
        success, msg = engine.take_cards(player_idx)
        result = {"success": success, "message": msg, "action": "take"}
    elif action_type == "bito":
        success, msg = engine.bito(player_idx)
        result = {"success": success, "message": msg, "action": "bito"}
    elif action_type == "pass":
        success, msg = engine.pass_turn(player_idx)
        result = {"success": success, "message": msg, "action": "pass"}
    
    await room.send_to(user_id, {"type": "action_result", "result": result})
    
    for uid, p in room.players.items():
        state = engine.get_game_state(p["idx"])
        state["type"] = "game_state"
        await p["ws"].send_str(json.dumps(state))
    
    if engine.phase.value == "ended":
        room.status = "ended"
        # Award results
        for uid, p in room.players.items():
            is_fool = engine.fool and engine.fool.user_id == uid
            award_game_result(uid, not is_fool)
        
        await room.broadcast({
            "type": "game_over",
            "fool": engine.fool.to_dict() if engine.fool else None,
            "scores": [p.to_dict() for p in engine.players]
        })

# ============== HTTP HANDLERS ==============

async def webapp_handler(request):
    try:
        with open("webapp/index.html", "r", encoding="utf-8") as f:
            return web.Response(text=f.read(), content_type="text/html")
    except FileNotFoundError:
        return web.Response(text="WebApp not found", status=404)

async def api_rooms(request):
    rooms = room_manager.list_public_rooms()
    return web.json_response({"rooms": rooms})

async def api_user_data(request):
    try:
        data = await request.json()
        user = get_user(data.get("user_id", 0))
        return web.json_response({
            "coins": user["coins"],
            "stars": user["stars"],
            "premium": is_premium(data.get("user_id", 0)),
            "rating": user["rating"],
            "games_played": user["games_played"],
            "games_won": user["games_won"]
        })
    except Exception as e:
        return web.json_response({"error": str(e)}, status=500)

# ============== MAIN ==============

async def main():
    app = web.Application()
    app.router.add_get("/", webapp_handler)
    app.router.add_get("/index.html", webapp_handler)
    app.router.add_get("/api/rooms", api_rooms)
    app.router.add_post("/api/user", api_user_data)
    app.router.add_get("/ws", websocket_handler)
    
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.getenv("PORT", "8080"))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()
    
    logger.info(f"🚀 Server on http://0.0.0.0:{port}")
    logger.info(f"🌐 WebSocket: ws://0.0.0.0:{port}/ws")
    
    await dp.start_polling(bot)
    app = web.Application()
    app.router.add_get("/", webapp_handler)
    app.router.add_get("/index.html", webapp_handler)
    app.router.add_get("/api/rooms", api_rooms)
    app.router.add_post("/api/user", api_user_data)
    app.router.add_get("/ws", websocket_handler)
    
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", 8080)
    await site.start()
    
    logger.info("🚀 Server on http://0.0.0.0:8080")
    logger.info("🌐 WebSocket: ws://0.0.0.0:8080/ws")
    
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
