import { useEffect, useRef, useState } from "react";
import { CssBaseline } from "@mui/material";
import { createRoom, getBackendWsUrl, joinRoom } from "./api";
import { GameTable } from "./components/GameTable";
import { Lobby } from "./components/Lobby";
import type { GameState, SessionInfo } from "./types";

export default function App() {
  const [session, setSession] = useState<SessionInfo | null>(null);
  const [gameState, setGameState] = useState<GameState | null>(null);
  const [error, setError] = useState<string | null>(null);
  const wsRef = useRef<WebSocket | null>(null);

  useEffect(() => {
    if (!session) return;
    const ws = new WebSocket(
      getBackendWsUrl(session.room_code, session.player_id, session.token)
    );
    wsRef.current = ws;

    ws.onmessage = (event) => {
      const msg = JSON.parse(event.data as string) as {
        type: string;
        state?: GameState;
        message?: string;
      };
      if (msg.type === "game_state_sync" && msg.state) {
        setGameState(msg.state);
        setError(null);
      } else if (msg.type === "error" && msg.message) {
        setError(msg.message);
      }
    };

    ws.onerror = () => setError("WebSocket connection error. Check WiFi.");

    return () => {
      ws.close();
      wsRef.current = null;
    };
  }, [session]);

  const sendAction = (payload: Record<string, unknown>) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify(payload));
    }
  };

  const handleCreateRoom = async (name: string) => {
    try {
      setError(null);
      const info = await createRoom(name);
      setSession(info);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not create room");
    }
  };

  const handleJoinRoom = async (code: string, name: string) => {
    try {
      setError(null);
      const info = await joinRoom(code, name);
      setSession(info);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not join room");
    }
  };

  return (
    <>
      <CssBaseline />
      {!session || !gameState || gameState.phase === "waiting" ? (
        <Lobby
          session={session}
          gameState={gameState}
          error={error}
          onCreateRoom={handleCreateRoom}
          onJoinRoom={handleJoinRoom}
          onStartGame={() => sendAction({ action: "start_game" })}
        />
      ) : (
        <GameTable
          session={session}
          state={gameState}
          error={error}
          onAction={sendAction}
        />
      )}
    </>
  );
}