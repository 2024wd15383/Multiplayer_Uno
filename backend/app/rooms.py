import random
import string
import uuid
from dataclasses import dataclass, field
from typing import Dict, Optional
from fastapi import WebSocket

from engine.game import RuleError, UnoGame
from engine.models import GameConfig


def _generate_room_code(length: int = 4) -> str:
    # Exclude confusing characters like O, 0, I, 1
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    return "".join(random.choices(alphabet, k=length))


@dataclass
class Room:
    code: str
    host_id: str
    game: UnoGame = field(default_factory=lambda: UnoGame(GameConfig()))
    connections: Dict[str, WebSocket] = field(default_factory=dict)
    tokens: Dict[str, str] = field(default_factory=dict)  # player_id -> secret token

    def verify_token(self, player_id: str, token: str) -> bool:
        return self.tokens.get(player_id) == token

    async def broadcast_state(self, event_type: str = "game_state_sync", extra: Optional[dict] = None) -> None:
        """Sends each connected player their own sanitized view of the game."""
        disconnected: list[str] = []
        for player_id, ws in list(self.connections.items()):
            payload = {
                "type": event_type,
                "room_code": self.code,
                "host_id": self.host_id,
                "state": self.game.get_sanitized_state(player_id),
            }
            if extra:
                payload.update(extra)
            try:
                await ws.send_json(payload)
            except Exception:
                disconnected.append(player_id)

        for pid in disconnected:
            self.connections.pop(pid, None)


class RoomManager:
    def __init__(self) -> None:
        self.rooms: Dict[str, Room] = {}

    def create_room(self, host_name: str) -> tuple[Room, str, str]:
        code = _generate_room_code()
        while code in self.rooms:
            code = _generate_room_code()

        player_id = uuid.uuid4().hex[:8]
        token = uuid.uuid4().hex

        room = Room(code=code, host_id=player_id)
        room.game.add_player(player_id, host_name.strip() or "Host")
        room.tokens[player_id] = token
        self.rooms[code] = room
        return room, player_id, token

    def join_room(self, code: str, player_name: str) -> tuple[Room, str, str]:
        room = self.get_room(code)
        if not room:
            raise RuleError(f"Room '{code}' not found.")

        player_id = uuid.uuid4().hex[:8]
        token = uuid.uuid4().hex
        room.game.add_player(player_id, player_name.strip() or "Player")
        room.tokens[player_id] = token
        return room, player_id, token

    def get_room(self, code: str) -> Optional[Room]:
        return self.rooms.get(code.upper())


room_manager = RoomManager()