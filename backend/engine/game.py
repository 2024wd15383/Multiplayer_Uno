import random
from typing import Dict, List, Optional
from .deck import create_classic_deck, shuffle_deck
from .models import (
    Card,
    CardType,
    Color,
    GameConfig,
    GamePhase,
    PendingWD4,
    Player,
    VALID_ACTIVE_COLORS,
)


class RuleError(Exception):
    """Raised when a player attempts an illegal move."""


class UnoGame:
    def __init__(self, config: Optional[GameConfig] = None, rng: Optional[random.Random] = None):
        self.config = config or GameConfig()
        self.rng = rng or random.Random()

        self.players: List[Player] = []
        self.phase: GamePhase = GamePhase.WAITING
        self.draw_pile: List[Card] = []
        self.discard_pile: List[Card] = []
        self.active_color: Color = Color.RED
        self.direction: int = 1
        self.dealer_index: int = 0
        self.current_turn_index: int = 0

        # Turn & edge-case tracking
        self.drawn_card_id: Optional[str] = None
        self.pending_wd4: Optional[PendingWD4] = None
        self.uno_vulnerable_player_id: Optional[str] = None
        self.round_winner_id: Optional[str] = None
        self.match_winner_id: Optional[str] = None
        self.last_action: str = "Waiting for players..."

    # --- Setup & Helpers ---

    def add_player(self, player_id: str, name: str) -> Player:
        if self.phase != GamePhase.WAITING:
            raise RuleError("Cannot join after the game has started.")
        if len(self.players) >= 10:
            raise RuleError("Room is full (max 10 players).")
        if any(p.id == player_id for p in self.players):
            raise RuleError("Player ID already exists.")
        player = Player(id=player_id, name=name)
        self.players.append(player)
        return player

    def _get_player(self, player_id: str) -> Player:
        for p in self.players:
            if p.id == player_id:
                return p
        raise RuleError(f"Player '{player_id}' not found.")

    @property
    def current_player(self) -> Player:
        return self.players[self.current_turn_index]

    @property
    def top_card(self) -> Card:
        return self.discard_pile[-1]

    def _next_index(self, steps: int = 1) -> int:
        return (self.current_turn_index + (self.direction * steps)) % len(self.players)

    def _draw_cards(self, count: int) -> List[Card]:
        drawn: List[Card] = []
        for _ in range(count):
            if not self.draw_pile:
                self._reshuffle_discard_into_draw()
            if not self.draw_pile:
                break  # Edge case: all 108 cards are in players' hands
            drawn.append(self.draw_pile.pop())
        return drawn

    def _reshuffle_discard_into_draw(self) -> None:
        if len(self.discard_pile) <= 1:
            return
        top = self.discard_pile.pop()
        self.draw_pile = shuffle_deck(self.discard_pile, self.rng)
        self.discard_pile = [top]

    # --- Round Initialization ---

    def start_round(self) -> None:
        if len(self.players) < 2:
            raise RuleError("At least 2 players are required to start.")
        if self.phase == GamePhase.MATCH_OVER:
            raise RuleError("Match is already over.")

        self.draw_pile = shuffle_deck(create_classic_deck(), self.rng)
        self.discard_pile = []
        self.direction = 1
        self.drawn_card_id = None
        self.pending_wd4 = None
        self.uno_vulnerable_player_id = None
        self.round_winner_id = None

        for p in self.players:
            p.hand = self._draw_cards(7)
            p.called_uno = False

        # Flip opening card; reshuffle if Wild Draw Four
        while True:
            first_card = self.draw_pile.pop()
            if first_card.card_type == CardType.WILD_DRAW_FOUR:
                self.draw_pile.insert(0, first_card)
                shuffle_deck(self.draw_pile, self.rng)
            else:
                self.discard_pile.append(first_card)
                break

        self.phase = GamePhase.PLAYING
        self.current_turn_index = (self.dealer_index + 1) % len(self.players)
        self.active_color = first_card.color

        # Apply official opening card rules
        if first_card.card_type == CardType.SKIP:
            skipped = self.current_player.name
            self.current_turn_index = self._next_index(1)
            self.last_action = f"Opening card is Skip! {skipped} loses their turn."
        elif first_card.card_type == CardType.REVERSE:
            self.direction = -1
            self.current_turn_index = self.dealer_index
            self.last_action = f"Opening card is Reverse! {self.current_player.name} starts."
        elif first_card.card_type == CardType.DRAW_TWO:
            victim = self.current_player
            victim.hand.extend(self._draw_cards(2))
            self.current_turn_index = self._next_index(1)
            self.last_action = f"Opening card is Draw Two! {victim.name} draws 2 and is skipped."
        elif first_card.card_type == CardType.WILD:
            # Active color remains WILD until the first player plays any color
            self.last_action = f"Opening card is Wild! {self.current_player.name} chooses the color."
        else:
            self.last_action = f"Round started. {self.current_player.name}'s turn."

    # --- Core Gameplay ---

    def can_play_card(self, card: Card) -> bool:
        if card.card_type in (CardType.WILD, CardType.WILD_DRAW_FOUR):
            return True
        if self.active_color == Color.WILD:
            return True
        if card.color == self.active_color:
            return True
        top = self.top_card
        if card.card_type == CardType.NUMBER and top.card_type == CardType.NUMBER:
            return card.value == top.value
        if card.card_type != CardType.NUMBER and card.card_type == top.card_type:
            return True
        return False

    def play_card(
        self, player_id: str, card_id: str, chosen_color: Optional[Color] = None
    ) -> None:
        if self.phase != GamePhase.PLAYING:
            raise RuleError("Cannot play a card right now.")
        if self.current_player.id != player_id:
            raise RuleError("It is not your turn.")

        # If the player already drew a card this turn, they may ONLY play that exact card
        if self.drawn_card_id is not None and card_id != self.drawn_card_id:
            raise RuleError("After drawing, you may only play the drawn card or pass.")

        player = self.current_player
        card = next((c for c in player.hand if c.id == card_id), None)
        if not card:
            raise RuleError("Card not in your hand.")
        if not self.can_play_card(card):
            raise RuleError("Card does not match active color, number, or symbol.")

        if card.card_type in (CardType.WILD, CardType.WILD_DRAW_FOUR):
            if chosen_color not in VALID_ACTIVE_COLORS:
                raise RuleError("You must choose a valid color (red, yellow, green, blue).")

        # Playing a card closes any previous player's UNO catch window
        self.uno_vulnerable_player_id = None
        self.drawn_card_id = None

        # Check WD4 legality BEFORE removing card from hand
        previous_color = self.active_color
        had_matching_color = any(
            c.id != card.id and c.color == previous_color for c in player.hand
        )

        # Commit card to discard pile
        player.hand.remove(card)
        self.discard_pile.append(card)
        self.active_color = chosen_color if chosen_color else card.color

        # Track UNO vulnerability if down to 1 card
        if len(player.hand) == 1:
            if not player.called_uno:
                self.uno_vulnerable_player_id = player.id
        else:
            player.called_uno = False

        # Check if player just went out (0 cards)
        if len(player.hand) == 0:
            if card.card_type == CardType.DRAW_TWO:
                victim = self.players[self._next_index(1)]
                victim.hand.extend(self._draw_cards(2))
            elif card.card_type == CardType.WILD_DRAW_FOUR:
                victim = self.players[self._next_index(1)]
                victim.hand.extend(self._draw_cards(4))
            self._finish_round(player)
            return

        # Resolve card effects & advance turn
        if card.card_type == CardType.SKIP:
            self.last_action = f"{player.name} played {card.color.value} Skip."
            self.current_turn_index = self._next_index(2)

        elif card.card_type == CardType.REVERSE:
            self.last_action = f"{player.name} played {card.color.value} Reverse."
            if len(self.players) == 2:
                # Official 2-player rule: Reverse acts as Skip
                self.current_turn_index = self._next_index(2)
            else:
                self.direction *= -1
                self.current_turn_index = self._next_index(1)

        elif card.card_type == CardType.DRAW_TWO:
            victim = self.players[self._next_index(1)]
            victim.hand.extend(self._draw_cards(2))
            self.last_action = f"{player.name} played Draw Two! {victim.name} draws 2."
            self.current_turn_index = self._next_index(2)

        elif card.card_type == CardType.WILD_DRAW_FOUR:
            victim = self.players[self._next_index(1)]
            self.pending_wd4 = PendingWD4(
                offender_id=player.id,
                target_id=victim.id,
                previous_active_color=previous_color,
                had_matching_color=had_matching_color,
            )
            self.phase = GamePhase.AWAITING_WD4_RESPONSE
            self.last_action = (
                f"{player.name} played Wild Draw Four ({self.active_color.value}). "
                f"{victim.name} may accept or challenge."
            )

        else:
            label = str(card.value) if card.card_type == CardType.NUMBER else card.card_type.value
            self.last_action = f"{player.name} played {self.active_color.value} {label}."
            self.current_turn_index = self._next_index(1)

    def draw_card(self, player_id: str) -> Card:
        if self.phase != GamePhase.PLAYING:
            raise RuleError("Cannot draw right now.")
        if self.current_player.id != player_id:
            raise RuleError("It is not your turn.")
        if self.drawn_card_id is not None:
            raise RuleError("You already drew a card this turn. Play it or pass.")

        # Drawing a card closes any previous player's UNO catch window
        self.uno_vulnerable_player_id = None

        player = self.current_player
        drawn = self._draw_cards(1)
        if not drawn:
            self.current_turn_index = self._next_index(1)
            raise RuleError("No cards left to draw.")

        card = drawn[0]
        player.hand.append(card)
        player.called_uno = False

        if self.can_play_card(card):
            self.drawn_card_id = card.id
            self.last_action = f"{player.name} drew a playable card."
        else:
            self.last_action = f"{player.name} drew a card and ended their turn."
            self.current_turn_index = self._next_index(1)
        return card

    def pass_turn(self, player_id: str) -> None:
        if self.phase != GamePhase.PLAYING:
            raise RuleError("Cannot pass right now.")
        if self.current_player.id != player_id:
            raise RuleError("It is not your turn.")
        if self.drawn_card_id is None:
            raise RuleError("You must draw a card before passing.")

        self.drawn_card_id = None
        self.last_action = f"{self.current_player.name} kept the drawn card and passed."
        self.current_turn_index = self._next_index(1)

    # --- Wild Draw Four Challenge ---

    def respond_to_wd4(self, player_id: str, challenge: bool) -> dict:
        if self.phase != GamePhase.AWAITING_WD4_RESPONSE or not self.pending_wd4:
            raise RuleError("No Wild Draw Four response is pending.")
        if player_id != self.pending_wd4.target_id:
            raise RuleError("Only the targeted player can respond to Wild Draw Four.")

        pending = self.pending_wd4
        offender = self._get_player(pending.offender_id)
        target = self._get_player(pending.target_id)
        self.pending_wd4 = None
        self.phase = GamePhase.PLAYING

        if not challenge:
            target.hand.extend(self._draw_cards(4))
            self.current_turn_index = self._next_index(2)
            self.last_action = f"{target.name} accepted Wild Draw Four and drew 4 cards."
            return {"challenged": False, "guilty": None}

        if pending.had_matching_color:
            # Offender bluffed and got caught: offender draws 4, target takes their turn
            offender.hand.extend(self._draw_cards(4))
            offender.called_uno = False
            self.current_turn_index = self._next_index(1)
            self.last_action = (
                f"Challenge SUCCEEDED! {offender.name} had {pending.previous_active_color.value} "
                f"and draws 4 cards."
            )
            return {"challenged": True, "guilty": True}
        else:
            # Offender was innocent: challenger draws 6 and loses their turn
            target.hand.extend(self._draw_cards(6))
            self.current_turn_index = self._next_index(2)
            self.last_action = (
                f"Challenge FAILED! {offender.name} was innocent. {target.name} draws 6 cards."
            )
            return {"challenged": True, "guilty": False}

    # --- UNO Call & Catch ---

    def call_uno(self, player_id: str) -> None:
        player = self._get_player(player_id)
        if len(player.hand) > 2:
            raise RuleError("You can only call UNO when you have 1 or 2 cards left.")
        player.called_uno = True
        if self.uno_vulnerable_player_id == player_id:
            self.uno_vulnerable_player_id = None
        self.last_action = f"{player.name} shouted UNO!"

    def catch_uno(self, catcher_id: str, target_id: str) -> None:
        if catcher_id == target_id:
            raise RuleError("You cannot catch yourself.")
        if self.uno_vulnerable_player_id != target_id:
            raise RuleError("That player is not vulnerable to an UNO catch right now.")

        catcher = self._get_player(catcher_id)
        target = self._get_player(target_id)
        target.hand.extend(self._draw_cards(2))
        target.called_uno = False
        self.uno_vulnerable_player_id = None
        self.last_action = f"{catcher.name} caught {target.name} not saying UNO! (+2 cards)"

    # --- Scoring & Sanitized Views ---

    def _finish_round(self, winner: Player) -> None:
        points_earned = sum(
            card.points()
            for p in self.players
            if p.id != winner.id
            for card in p.hand
        )
        winner.score += points_earned
        self.round_winner_id = winner.id
        self.dealer_index = (self.dealer_index + 1) % len(self.players)

        if winner.score >= self.config.target_score:
            self.phase = GamePhase.MATCH_OVER
            self.match_winner_id = winner.id
            self.last_action = f"{winner.name} wins the match with {winner.score} points!"
        else:
            self.phase = GamePhase.ROUND_OVER
            self.last_action = f"{winner.name} wins the round (+{points_earned} pts)!"

    def get_sanitized_state(self, viewer_id: str) -> Dict:
        """Returns a safe per-player state payload with opponent hands hidden."""
        viewer = self._get_player(viewer_id)
        return {
            "phase": self.phase.value,
            "active_color": self.active_color.value,
            "direction": self.direction,
            "current_turn_player_id": self.current_player.id if self.players else None,
            "top_card": self.top_card.to_dict() if self.discard_pile else None,
            "draw_pile_count": len(self.draw_pile),
            "drawn_card_id": self.drawn_card_id if self.current_player.id == viewer_id else None,
            "uno_vulnerable_player_id": self.uno_vulnerable_player_id,
            "pending_wd4_target_id": self.pending_wd4.target_id if self.pending_wd4 else None,
            "last_action": self.last_action,
            "my_hand": [c.to_dict() for c in viewer.hand],
            "players": [
                {
                    "id": p.id,
                    "name": p.name,
                    "card_count": len(p.hand),
                    "score": p.score,
                    "called_uno": p.called_uno,
                }
                for p in self.players
            ],
        }