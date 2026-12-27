from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_lan_info_endpoint():
    res = client.get("/api/lan-info")
    assert res.status_code == 200
    assert "local_ip" in res.json()


def test_room_lifecycle_and_sanitized_websockets():
    # 1. Host creates a room
    create_res = client.post("/api/rooms", json={"name": "Anurag"})
    assert create_res.status_code == 200
    host = create_res.json()
    code = host["room_code"]

    # 2. Second player joins
    join_res = client.post(f"/api/rooms/{code}/join", json={"name": "Aman"})
    assert join_res.status_code == 200
    guest = join_res.json()

    # 3. Both connect via WebSockets
    with (
        client.websocket_connect(f"/ws/{code}/{host['player_id']}?token={host['token']}") as ws_host,
        client.websocket_connect(f"/ws/{code}/{guest['player_id']}?token={guest['token']}") as ws_guest,
    ):
        # Drain initial connect syncs
        ws_host.receive_json()  # host connect
        ws_host.receive_json()  # guest connect broadcast
        ws_guest.receive_json()  # guest connect broadcast

        # 4. Guest tries to start game (should fail)
        ws_guest.send_json({"action": "start_game"})
        err = ws_guest.receive_json()
        assert err["type"] == "error"
        assert "host" in err["message"].lower()

        # 5. Host starts game
        ws_host.send_json({"action": "start_game"})
        host_sync = ws_host.receive_json()
        guest_sync = ws_guest.receive_json()

        assert host_sync["state"]["phase"] == "playing"
        assert len(host_sync["state"]["my_hand"]) == 7
        assert len(guest_sync["state"]["my_hand"]) == 7

        # Verify hands are distinct and opponent hands are not leaked
        host_card_ids = {c["id"] for c in host_sync["state"]["my_hand"]}
        guest_card_ids = {c["id"] for c in guest_sync["state"]["my_hand"]}
        assert host_card_ids.isdisjoint(guest_card_ids)
        for p in host_sync["state"]["players"]:
            assert "hand" not in p