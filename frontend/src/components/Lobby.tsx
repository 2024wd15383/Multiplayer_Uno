import { useEffect, useState } from "react";
import {
  Alert,
  Box,
  Button,
  Card as MuiCard,
  CardContent,
  Chip,
  Divider,
  Stack,
  TextField,
  Typography,
} from "@mui/material";
import { QRCodeSVG } from "qrcode.react";
import { fetchLanIp } from "../api";
import type { GameState, SessionInfo } from "../types";

interface LobbyProps {
  session: SessionInfo | null;
  gameState: GameState | null;
  error: string | null;
  onCreateRoom: (name: string) => Promise<void>;
  onJoinRoom: (code: string, name: string) => Promise<void>;
  onStartGame: () => void;
}

export function Lobby({
  session,
  gameState,
  error,
  onCreateRoom,
  onJoinRoom,
  onStartGame,
}: LobbyProps) {
  const [name, setName] = useState("");
  const [roomCode, setRoomCode] = useState(() => {
    const params = new URLSearchParams(window.location.search);
    return params.get("room")?.toUpperCase() ?? "";
  });
  const [lanIp, setLanIp] = useState<string>(window.location.hostname);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    fetchLanIp().then(setLanIp).catch(() => {});
  }, []);

  if (session && gameState) {
    const port = window.location.port ? `:${window.location.port}` : "";
    const joinUrl = `http://${lanIp}${port}/?room=${session.room_code}`;
    const canStart = session.is_host && gameState.players.length >= 2;

    return (
      <Box sx={{ maxWidth: 460, mx: "auto", mt: 3, px: 2 }}>
        <MuiCard elevation={4} sx={{ borderRadius: 3 }}>
          <CardContent>
            <Stack spacing={2.5} sx={{ alignItems: "center" }}>
              <Typography variant="h5" sx={{ fontWeight: 800 }}>
                Room Code: {session.room_code}
              </Typography>

              <Box sx={{ p: 1.5, bgcolor: "#FFF", borderRadius: 2, border: "1px solid #E0E0E0" }}>
                <QRCodeSVG value={joinUrl} size={160} />
              </Box>

              <Typography variant="caption" color="text.secondary" sx={{ textAlign: "center" }}>
                Friends on the same WiFi can scan this QR code or open:
                <br />
                <strong>{joinUrl}</strong>
              </Typography>

              <Divider flexItem />

              <Box sx={{ width: "100%" }}>
                <Typography variant="subtitle2" sx={{ mb: 1, fontWeight: 700 }}>
                  Players ({gameState.players.length}/10)
                </Typography>
                <Stack direction="row" spacing={1} useFlexGap sx={{ flexWrap: "wrap" }}>
                  {gameState.players.map((p) => (
                    <Chip
                      key={p.id}
                      label={p.id === session.player_id ? `${p.name} (You)` : p.name}
                      color={p.id === session.player_id ? "primary" : "default"}
                    />
                  ))}
                </Stack>
              </Box>

              {session.is_host ? (
                <Button
                  variant="contained"
                  size="large"
                  fullWidth
                  disabled={!canStart}
                  onClick={onStartGame}
                >
                  {canStart ? "Start Game" : "Waiting for at least 2 players..."}
                </Button>
              ) : (
                <Typography variant="body2" color="text.secondary">
                  Waiting for the host to start the game...
                </Typography>
              )}
            </Stack>
          </CardContent>
        </MuiCard>
      </Box>
    );
  }

  return (
    <Box sx={{ maxWidth: 420, mx: "auto", mt: 5, px: 2 }}>
      <MuiCard elevation={4} sx={{ borderRadius: 3 }}>
        <CardContent>
          <Stack spacing={2.5}>
            <Typography variant="h4" sx={{ fontWeight: 900, textAlign: "center", color: "#D32F2F" }}>
              UNO LAN
            </Typography>

            {error && <Alert severity="error">{error}</Alert>}

            <TextField
              label="Your Nickname"
              value={name}
              onChange={(e) => setName(e.target.value)}
              fullWidth
              autoFocus
            />

            <Button
              variant="contained"
              size="large"
              disabled={busy || !name.trim()}
              onClick={async () => {
                setBusy(true);
                try {
                  await onCreateRoom(name);
                } finally {
                  setBusy(false);
                }
              }}
            >
              Create New Room
            </Button>

            <Divider>OR JOIN A ROOM</Divider>

            <Stack direction="row" spacing={1}>
              <TextField
                label="4-Letter Code"
                value={roomCode}
                onChange={(e) => setRoomCode(e.target.value.toUpperCase())}
                slotProps={{ htmlInput: { maxLength: 4 } }}
                fullWidth
              />
              <Button
                variant="outlined"
                disabled={busy || !name.trim() || roomCode.trim().length < 4}
                onClick={async () => {
                  setBusy(true);
                  try {
                    await onJoinRoom(roomCode, name);
                  } finally {
                    setBusy(false);
                  }
                }}
              >
                Join
              </Button>
            </Stack>
          </Stack>
        </CardContent>
      </MuiCard>
    </Box>
  );
}