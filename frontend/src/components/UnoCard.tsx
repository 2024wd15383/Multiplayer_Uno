import { Box, Typography } from "@mui/material";
import type { Card } from "../types";
import { CARD_COLOR_HEX } from "./cardColors";

function getCardLabel(card: Card): string {
  switch (card.card_type) {
    case "number":
      return String(card.value ?? 0);
    case "skip":
      return "⊘";
    case "reverse":
      return "⇄";
    case "draw_two":
      return "+2";
    case "wild":
      return "W";
    case "wild_draw_four":
      return "+4";
  }
}

interface UnoCardProps {
  card: Card;
  playable?: boolean;
  disabled?: boolean;
  size?: "small" | "large";
  onClick?: () => void;
}

export function UnoCard({
  card,
  playable = false,
  disabled = false,
  size = "small",
  onClick,
}: UnoCardProps) {
  const label = getCardLabel(card);
  const bg = CARD_COLOR_HEX[card.color];
  const width = size === "large" ? 96 : 72;
  const height = size === "large" ? 140 : 108;

  return (
    <Box
      onClick={disabled ? undefined : onClick}
      sx={{
        width,
        height,
        minWidth: width,
        borderRadius: 2.5,
        bgcolor: bg,
        border: "3px solid #FFFFFF",
        boxShadow: playable ? "0 6px 18px rgba(0,0,0,0.45)" : 2,
        display: "flex",
        flexDirection: "column",
        justifyContent: "space-between",
        p: 0.75,
        position: "relative",
        userSelect: "none",
        cursor: disabled ? "default" : "pointer",
        opacity: disabled ? 0.45 : 1,
        transform: playable ? "translateY(-10px)" : "none",
        transition: "transform 0.15s ease, opacity 0.15s ease",
        "&:hover": disabled ? {} : { transform: "translateY(-14px)" },
      }}
    >
      <Typography sx={{ color: "#FFF", fontWeight: 800, fontSize: 13, lineHeight: 1 }}>
        {label}
      </Typography>

      <Box
        sx={{
          alignSelf: "center",
          width: "75%",
          height: "55%",
          borderRadius: "50%",
          bgcolor: "rgba(255,255,255,0.2)",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
        }}
      >
        <Typography
          sx={{
            color: "#FFF",
            fontWeight: 900,
            fontSize: size === "large" ? 34 : 24,
            textShadow: "1px 2px 4px rgba(0,0,0,0.4)",
          }}
        >
          {label}
        </Typography>
      </Box>

      <Typography
        sx={{
          color: "#FFF",
          fontWeight: 800,
          fontSize: 13,
          lineHeight: 1,
          alignSelf: "flex-end",
        }}
      >
        {label}
      </Typography>
    </Box>
  );
}