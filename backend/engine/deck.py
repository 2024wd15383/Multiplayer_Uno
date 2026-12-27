import random
from typing import List
from .models import Card, CardType, Color, VALID_ACTIVE_COLORS


def create_classic_deck() -> List[Card]:
    """Generates the official 108-card UNO deck."""
    deck: List[Card] = []
    idx = 0

    for color in sorted(VALID_ACTIVE_COLORS, key=lambda c: c.value):
        deck.append(Card(id=f"c_{idx}", color=color, card_type=CardType.NUMBER, value=0))
        idx += 1

        for num in range(1, 10):
            for _ in range(2):
                deck.append(Card(id=f"c_{idx}", color=color, card_type=CardType.NUMBER, value=num))
                idx += 1

        for action in (CardType.SKIP, CardType.REVERSE, CardType.DRAW_TWO):
            for _ in range(2):
                deck.append(Card(id=f"c_{idx}", color=color, card_type=action))
                idx += 1

    for _ in range(4):
        deck.append(Card(id=f"c_{idx}", color=Color.WILD, card_type=CardType.WILD))
        idx += 1
    for _ in range(4):
        deck.append(Card(id=f"c_{idx}", color=Color.WILD, card_type=CardType.WILD_DRAW_FOUR))
        idx += 1

    return deck


def shuffle_deck(cards: List[Card], rng: random.Random | None = None) -> List[Card]:
    """In-place Fisher-Yates shuffle."""
    shuffler = rng or random
    shuffler.shuffle(cards)
    return cards