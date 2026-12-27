from dataclasses import dataclass, field
from enum import Enum
from typing import List, Optional


class Color(str, Enum):
    RED = "red"
    YELLOW = "yellow"
    GREEN = "green"
    BLUE = "blue"
    WILD = "wild"


VALID_ACTIVE_COLORS = {Color.RED, Color.YELLOW, Color.GREEN, Color.BLUE}


class CardType(str, Enum):
    NUMBER = "number"
    SKIP = "skip"
    REVERSE = "reverse"
    DRAW_TWO = "draw_two"
    WILD = "wild"
    WILD_DRAW_FOUR = "wild_draw_four"


class GamePhase(str, Enum):
    WAITING = "waiting"
    PLAYING = "playing"
    AWAITING_WD4_RESPONSE = "awaiting_wd4_response"
    ROUND_OVER = "round_over"
    MATCH_OVER = "match_over"

# 0-9 for NUMBER cards, None otherwise
# WILD and WILD_DRAW_FOUR
@dataclass(frozen=True)
class Card:
    id: str
    color: Color
    card_type: CardType
    value: Optional[int] = None

    def points(self) -> int:
        if self.card_type == CardType.NUMBER:
            return self.value or 0
        if self.card_type in (CardType.SKIP, CardType.REVERSE, CardType.DRAW_TWO):
            return 20
        return 50

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "color": self.color.value,
            "card_type": self.card_type.value,
            "value": self.value,
        }


@dataclass
class Player:
    id: str
    name: str
    hand: List[Card] = field(default_factory=list)
    score: int = 0
    called_uno: bool = False


@dataclass
class PendingWD4:
    offender_id: str
    target_id: str
    previous_active_color: Color
    had_matching_color: bool


@dataclass
class GameConfig:
    target_score: int = 500
    allow_stacking: bool = False