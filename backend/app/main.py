from fastapi import FastAPI, HTTPException, Query, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.lan import get_local_ip
from app.rooms import room_manager
from engine.game import RuleError
from engine.models import Color, GamePhase

app = FastAPI(title="UNO LAN Server")

# Allow connections from any device on the local WiFi
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class PlayerNameRequest(BaseModel):
    name: str


@app.get("/api/lan-info")
def lan_info():
    return {"local_ip": get_local_ip()}


@app.post("/api/rooms")
def create_room(req: PlayerNameRequest):
    room, player_id, token = room_manager.create_room(req.name)
    return {
        "room_code": room.code,
        "player_id": player_id,
        "token": token,
        "is_host": True,
    }


@app.post("/api/rooms/{code}/join")
def join_room(code: str, req: PlayerNameRequest):
    try:
        room, player_id, token = room_manager.join_room(code, req.name)
    except RuleError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return {
        "room_code": room.code,
        "player_id": player_id,
        "token": token,
        "is_host": False,
    }


@app.websocket("/ws/{code}/{player_id}")
async def game_websocket(
    websocket: WebSocket,
    code: str,
    player_id: str,
    token: str = Query(...),
):
    room = room_manager.get_room(code)
    if not room or not room.verify_token(player_id, token):
        await websocket.close(code=4003)
        return

    await websocket.accept()
    room.connections[player_id] = websocket

    # Immediately sync everyone so the lobby/table updates
    await room.broadcast_state()

    try:
        while True:
            data = await websocket.receive_json()
            action = data.get("action")
            extra_payload = None

            try:
                if action == "start_game":
                    if player_id != room.host_id:
                        raise RuleError("Only the room host can start the game.")
                    if room.game.phase != GamePhase.WAITING:
                        raise RuleError("Game has already started.")
                    room.game.start_round()

                elif action == "next_round":
                    if player_id != room.host_id:
                        raise RuleError("Only the room host can start the next round.")
                    if room.game.phase != GamePhase.ROUND_OVER:
                        raise RuleError("Round is not over yet.")
                    room.game.start_round()

                elif action == "play_card":
                    card_id = data.get("card_id")
                    raw_color = data.get("chosen_color")
                    chosen_color = Color(raw_color) if raw_color else None
                    room.game.play_card(player_id, card_id, chosen_color=chosen_color)

                elif action == "draw_card":
                    room.game.draw_card(player_id)

                elif action == "pass_turn":
                    room.game.pass_turn(player_id)

                elif action == "call_uno":
                    room.game.call_uno(player_id)

                elif action == "catch_uno":
                    target_id = data.get("target_id")
                    room.game.catch_uno(player_id, target_id)

                elif action == "respond_wd4":
                    challenge = bool(data.get("challenge", False))
                    result = room.game.respond_to_wd4(player_id, challenge=challenge)
                    extra_payload = {"challenge_result": result}

                else:
                    raise RuleError(f"Unknown action: {action}")

                await room.broadcast_state(extra=extra_payload)

            except (RuleError, ValueError) as exc:
                await websocket.send_json({"type": "error", "message": str(exc)})

    except WebSocketDisconnect:
        if room.connections.get(player_id) is websocket:
            room.connections.pop(player_id, None)