import { useState } from "react";
import {
  Alert,
  Box,
  Button,
  Chip,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  Paper,
  Stack,
  Typography,
} from "@mui/material";
import type { ActiveColor, Card, GameState, SessionInfo } from "../types";
import { UnoCard } from "./UnoCard";
import { CARD_COLOR_HEX } from "./cardColors";

interface GameTableProps {
  session: SessionInfo;
  state: GameState;
  error: string | null;
  onAction: (payload: Record<string, unknown>) => void;
}

function canPlayCardLocally(card: Card, state: GameState): boolean {
  if (state.drawn_card_id && card.id !== state.drawn_card_id) {
    return false;
  }
  if (card.card_type === "wild" || card.card_type === "wild_draw_four") {
    return true;
  }
  if (state.active_color === "wild") return true;
  if (card.color === state.active_color) return true;
  if (!state.top_card) return false;
  if (card.card_type === "number" && state.top_card.card_type === "number") {
    return card.value === state.top_card.value;
  }
  return card.card_type !== "number" && card.card_type === state.top_card.card_type;
}

export function GameTable({ session, state, error, onAction }: GameTableProps) {
  const [pendingWildCard, setPendingWildCard] = useState<Card | null>(null);

  const isMyTurn =
    state.phase === "playing" && state.current_turn_player_id === session.player_id;
  const isWd4Target =
    state.phase === "awaiting_wd4_response" &&
    state.pending_wd4_target_id === session.player_id;
  const opponents = state.players.filter((p) => p.id !== session.player_id);
  const me = state.players.find((p) => p.id === session.player_id);

  const handleCardClick = (card: Card) => {
    if (!isMyTurn || !canPlayCardLocally(card, state)) return;
    if (card.card_type === "wild" || card.card_type === "wild_draw_four") {
      setPendingWildCard(card);
    } else {
      onAction({ action: "play_card", card_id: card.id });
    }
  };

  const handleWildColorSelect = (color: ActiveColor) => {
    if (!pendingWildCard) return;
    onAction({
      action: "play_card",
      card_id: pendingWildCard.id,
      chosen_color: color,
    });
    setPendingWildCard(null);
  };

  return (
    <Box
      sx={{
        minHeight: "100vh",
        bgcolor: "#121212",
        color: "#FFF",
        display: "flex",
        flexDirection: "column",
        justifyContent: "space-between",
        p: 2,
      }}
    >
      {/* Top: Opponents Bar */}
      <Stack direction="row" spacing={1.5} sx={{ overflowX: "auto", pb: 1 }}>
        {opponents.map((opp) => {
          const active = state.current_turn_player_id === opp.id;
          const vulnerable = state.uno_vulnerable_player_id === opp.id;
          return (
            <Paper
              key={opp.id}
              sx={{
                p: 1.25,
                minWidth: 120,
                bgcolor: active ? "#263238" : "#1E1E1E",
                border: active ? "2px solid #FFB300" : "1px solid #333",
                color: "#FFF",
                borderRadius: 2,
              }}
            >
              <Typography variant="subtitle2" sx={{ fontWeight: 700 }} noWrap>
                {opp.name}
              </Typography>
              <Typography variant="caption" sx={{ color: "#BDBDBD", display: "block" }}>
                Cards: <strong>{opp.card_count}</strong> • Pts: {opp.score}
              </Typography>
              {opp.called_uno && (
                <Chip label="UNO!" size="small" color="error" sx={{ mt: 0.5, height: 20 }} />
              )}
              {vulnerable && (
                <Button
                  size="small"
                  variant="contained"
                  color="warning"
                  fullWidth
                  sx={{ mt: 0.75, fontSize: 11 }}
                  onClick={() => onAction({ action: "catch_uno", target_id: opp.id })}
                >
                  Catch UNO!
                </Button>
              )}
            </Paper>
          );
        })}
      </Stack>

      {/* Center: Discard & Draw Piles */}
      <Stack spacing={2} sx={{ alignItems: "center", my: 2 }}>
        <Chip
          label={state.last_action}
          sx={{ bgcolor: "#2C2C2C", color: "#FFF", maxWidth: "95%" }}
        />
        {error && <Alert severity="error">{error}</Alert>}

        <Stack direction="row" spacing={4} sx={{ alignItems: "center" }}>
          {/* Draw Pile */}
          <Box
            onClick={() => {
              if (isMyTurn && !state.drawn_card_id) {
                onAction({ action: "draw_card" });
              }
            }}
            sx={{
              width: 96,
              height: 140,
              borderRadius: 2.5,
              bgcolor: "#212121",
              border: isMyTurn && !state.drawn_card_id ? "3px solid #FFB300" : "3px solid #757575",
              display: "flex",
              flexDirection: "column",
              alignItems: "center",
              justifyContent: "center",
              cursor: isMyTurn && !state.drawn_card_id ? "pointer" : "default",
            }}
          >
            <Typography sx={{ fontWeight: 900, color: "#D32F2F", fontSize: 22 }}>UNO</Typography>
            <Typography variant="caption" sx={{ color: "#BDBDBD" }}>
              Draw ({state.draw_pile_count})
            </Typography>
          </Box>

          {/* Discard Pile */}
          <Box
            sx={{
              p: 1,
              borderRadius: 3.5,
              border: `4px solid ${CARD_COLOR_HEX[state.active_color]}`,
            }}
          >
            {state.top_card && <UnoCard card={state.top_card} size="large" disabled />}
          </Box>
        </Stack>

        <Stack direction="row" spacing={1.5} sx={{ alignItems: "center" }}>
          <Chip
            size="small"
            label={`Color: ${state.active_color.toUpperCase()}`}
            sx={{ bgcolor: CARD_COLOR_HEX[state.active_color], color: "#FFF", fontWeight: 700 }}
          />
          <Chip
            size="small"
            label={state.direction === 1 ? "Clockwise ↻" : "Counter-Clockwise ↺"}
            sx={{ bgcolor: "#333", color: "#FFF" }}
          />
        </Stack>
      </Stack>

      {/* Bottom: My Controls & Hand */}
      <Box>
        <Stack direction="row" spacing={1.5} sx={{ justifyContent: "center", mb: 1.5 }}>
          <Typography variant="subtitle1" sx={{ fontWeight: 700, alignSelf: "center" }}>
            {isMyTurn ? "YOUR TURN" : "Waiting..."} ({me?.score ?? 0} pts)
          </Typography>

          {isMyTurn && state.drawn_card_id && (
            <Button
              variant="contained"
              color="secondary"
              size="small"
              onClick={() => onAction({ action: "pass_turn" })}
            >
              Keep & Pass
            </Button>
          )}

          {state.my_hand.length <= 2 && !me?.called_uno && (
            <Button
              variant="contained"
              color="error"
              size="small"
              onClick={() => onAction({ action: "call_uno" })}
            >
              Shout UNO!
            </Button>
          )}
        </Stack>

        <Stack
          direction="row"
          spacing={1}
          sx={{
            overflowX: "auto",
            pt: 2,
            pb: 1,
            px: 1,
            justifyContent: state.my_hand.length <= 5 ? "center" : "flex-start",
          }}
        >
          {state.my_hand.map((card) => {
            const playable = isMyTurn && canPlayCardLocally(card, state);
            return (
              <UnoCard
                key={card.id}
                card={card}
                playable={playable}
                disabled={!playable}
                onClick={() => handleCardClick(card)}
              />
            );
          })}
        </Stack>
      </Box>

      {/* Wild Color Picker Modal */}
      <Dialog open={Boolean(pendingWildCard)} onClose={() => setPendingWildCard(null)}>
        <DialogTitle>Choose Active Color</DialogTitle>
        <DialogContent>
          <Stack direction="row" spacing={1.5} sx={{ py: 1 }}>
            {(["red", "yellow", "green", "blue"] as ActiveColor[]).map((color) => (
              <Button
                key={color}
                variant="contained"
                onClick={() => handleWildColorSelect(color)}
                sx={{ bgcolor: CARD_COLOR_HEX[color], color: "#FFF", fontWeight: 700 }}
              >
                {color.toUpperCase()}
              </Button>
            ))}
          </Stack>
        </DialogContent>
      </Dialog>

      {/* Wild Draw Four Challenge Modal */}
      <Dialog open={isWd4Target}>
        <DialogTitle>Wild Draw Four Played!</DialogTitle>
        <DialogContent>
          <Typography>
            You were hit with a Wild Draw Four. Do you want to accept 4 cards or challenge if the
            player bluffed? (Failed challenge = 6 cards).
          </Typography>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => onAction({ action: "respond_wd4", challenge: false })}>
            Accept (+4)
          </Button>
          <Button
            variant="contained"
            color="error"
            onClick={() => onAction({ action: "respond_wd4", challenge: true })}
          >
            Challenge Bluff
          </Button>
        </DialogActions>
      </Dialog>

      {/* Round Over / Match Over Modal */}
      <Dialog open={state.phase === "round_over" || state.phase === "match_over"}>
        <DialogTitle>
          {state.phase === "match_over" ? "Match Over!" : "Round Over!"}
        </DialogTitle>
        <DialogContent>
          <Typography sx={{ mb: 2 }}>{state.last_action}</Typography>
          <Stack spacing={1}>
            {[...state.players]
              .sort((a, b) => b.score - a.score)
              .map((p) => (
                <Typography key={p.id}>
                  <strong>{p.name}</strong>: {p.score} pts ({p.card_count} cards left)
                </Typography>
              ))}
          </Stack>
        </DialogContent>
        <DialogActions>
          {state.phase === "round_over" && session.is_host && (
            <Button variant="contained" onClick={() => onAction({ action: "next_round" })}>
              Start Next Round
            </Button>
          )}
        </DialogActions>
      </Dialog>
    </Box>
  );
}