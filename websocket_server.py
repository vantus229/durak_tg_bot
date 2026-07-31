import asyncio
import json
import logging
import time
from typing import Dict, Set, Optional
from aiohttp import web

logger = logging.getLogger(__name__)

class GameRoom:
    """Комната для мультиплеерной игры"""
    
    def __init__(self, room_id: str, host_id: int, host_name: str, mode: str = "podkidnoy", max_players: int = 4):
        self.room_id = room_id
        self.host_id = host_id
        self.mode = mode
        self.max_players = max_players
        self.players: Dict[int, dict] = {}  # user_id -> {name, avatar, ws, ready}
        self.spectators: Dict[int, web.WebSocketResponse] = {}
        self.status = "waiting"  # waiting, playing, ended
        self.game_engine = None
        self.created_at = time.time()
        self.chat_history: list = []
        self.turn_timer_task: Optional[asyncio.Task] = None
        
    def add_player(self, user_id: int, name: str, avatar: str, ws: web.WebSocketResponse) -> bool:
        if len(self.players) >= self.max_players or self.status != "waiting":
            return False
        self.players[user_id] = {
            "name": name, "avatar": avatar, "ws": ws,
            "ready": False, "idx": len(self.players)
        }
        return True
    
    def remove_player(self, user_id: int):
        if user_id in self.players:
            del self.players[user_id]
            # Reassign indices
            for i, (uid, p) in enumerate(self.players.items()):
                p["idx"] = i
    
    def add_spectator(self, user_id: int, ws: web.WebSocketResponse):
        self.spectators[user_id] = ws
    
    def remove_spectator(self, user_id: int):
        self.spectators.pop(user_id, None)
    
    def set_ready(self, user_id: int, ready: bool):
        if user_id in self.players:
            self.players[user_id]["ready"] = ready
    
    def all_ready(self) -> bool:
        return len(self.players) >= 2 and all(p["ready"] for p in self.players.values())
    
    def get_state(self) -> dict:
        return {
            "room_id": self.room_id,
            "status": self.status,
            "mode": self.mode,
            "max_players": self.max_players,
            "players": [
                {"user_id": uid, "name": p["name"], "avatar": p["avatar"], 
                 "ready": p["ready"], "idx": p["idx"]} 
                for uid, p in self.players.items()
            ],
            "spectator_count": len(self.spectators),
            "created_at": self.created_at,
            "chat": self.chat_history[-20:]
        }
    
    async def broadcast(self, message: dict, exclude: int = None):
        """Отправить всем игрокам и зрителям"""
        data = json.dumps(message)
        tasks = []
        for uid, p in self.players.items():
            if uid != exclude and p["ws"] and not p["ws"].closed:
                tasks.append(p["ws"].send_str(data))
        for uid, ws in self.spectators.items():
            if uid != exclude and not ws.closed:
                tasks.append(ws.send_str(data))
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
    
    async def send_to(self, user_id: int, message: dict):
        if user_id in self.players:
            ws = self.players[user_id]["ws"]
            if ws and not ws.closed:
                await ws.send_str(json.dumps(message))

class RoomManager:
    """Управление всеми комнатами"""
    
    def __init__(self):
        self.rooms: Dict[str, GameRoom] = {}
        self.player_rooms: Dict[int, str] = {}  # user_id -> room_id
        
    def create_room(self, host_id: int, host_name: str, mode: str = "podkidnoy", max_players: int = 4) -> str:
        room_id = f"room_{host_id}_{int(time.time() * 1000) % 10000}"
        room = GameRoom(room_id, host_id, host_name, mode, max_players)
        self.rooms[room_id] = room
        return room_id
    
    def get_room(self, room_id: str) -> Optional[GameRoom]:
        return self.rooms.get(room_id)
    
    def get_player_room(self, user_id: int) -> Optional[GameRoom]:
        rid = self.player_rooms.get(user_id)
        return self.rooms.get(rid) if rid else None
    
    def join_room(self, user_id: int, room_id: str) -> Optional[GameRoom]:
        room = self.rooms.get(room_id)
        if not room:
            return None
        # Leave previous room
        self.leave_all(user_id)
        self.player_rooms[user_id] = room_id
        return room
    
    def leave_all(self, user_id: int):
        rid = self.player_rooms.get(user_id)
        if rid and rid in self.rooms:
            room = self.rooms[rid]
            room.remove_player(user_id)
            room.remove_spectator(user_id)
            if len(room.players) == 0 and len(room.spectators) == 0:
                del self.rooms[rid]
        self.player_rooms.pop(user_id, None)
    
    def list_public_rooms(self) -> list:
        return [
            {"room_id": r.room_id, "host": r.players.get(r.host_id, {}).get("name", "???"),
             "players": len(r.players), "max": r.max_players, "mode": r.mode}
            for r in self.rooms.values() if r.status == "waiting"
        ]

room_manager = RoomManager()
