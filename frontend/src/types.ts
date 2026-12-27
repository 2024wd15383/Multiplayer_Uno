export type CardColor = "red" | "yellow" | "green" | "blue" | "wild";
export type ActiveColor = "red" | "yellow" | "green" | "blue";
export type CardType =
  | "number"
  | "skip"
  | "reverse"
  | "draw_two"
  | "wild"
  | "wild_draw_four";

export type GamePhase =
  | "waiting"
  | "playing"
  | "awaiting_wd4_response"
  | "round_over"
  | "match_over";

export interface Card {
  id: string;
  color: CardColor;
  card_type: CardType;
  value: number | null;
}

export interface PlayerSummary {
  id: string;
  name: string;
  card_count: number;
  score: number;
  called_uno: boolean;
}

export interface GameState {
  phase: GamePhase;
  active_color: CardColor;
  direction: 1 | -1;
  current_turn_player_id: string | null;
  top_card: Card | null;
  draw_pile_count: number;
  drawn_card_id: string | null;
  uno_vulnerable_player_id: string | null;
  pending_wd4_target_id: string | null;
  last_action: string;
  my_hand: Card[];
  players: PlayerSummary[];
}

export interface SessionInfo {
  room_code: string;
  player_id: string;
  token: string;
  is_host: boolean;
}