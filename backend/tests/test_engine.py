import random
import pytest
from engine.deck import create_classic_deck
from engine.game import RuleError, UnoGame
from engine.models import Card, CardType, Color, GamePhase


def test_classic_deck_distribution():
    deck = create_classic_deck()
    assert len(deck) == 108
    assert sum(1 for c in deck if c.card_type == CardType.NUMBER) == 76
    assert sum(1 for c in deck if c.card_type == CardType.WILD) == 4
    assert sum(1 for c in deck if c.card_type == CardType.WILD_DRAW_FOUR) == 4


def test_two_player_reverse_acts_as_skip():
    game = UnoGame(rng=random.Random(42))
    game.add_player("p1", "Anurag")
    game.add_player("p2", "Aman")
    game.start_round()

    # Force deterministic turn state
    game.current_turn_index = 0
    game.active_color = Color.RED
    game.discard_pile = [Card("top", Color.RED, CardType.NUMBER, 5)]
    rev_card = Card("rev_1", Color.RED, CardType.REVERSE)
    game.players[0].hand = [rev_card, Card("keep", Color.BLUE, CardType.NUMBER, 2)]

    game.play_card("p1", "rev_1")
    assert game.current_player.id == "p1"  # Turn immediately returns to p1


def test_wd4_challenge_guilty_and_innocent():
    game = UnoGame(rng=random.Random(1))
    game.add_player("p1", "Anurag")
    game.add_player("p2", "Aman")
    game.add_player("p3", "Ayush")
    game.start_round()

    # Case 1: Guilty (p1 holds a RED card while active_color is RED)
    game.current_turn_index = 0
    game.active_color = Color.RED
    game.discard_pile = [Card("top", Color.RED, CardType.NUMBER, 3)]
    wd4 = Card("wd4_1", Color.WILD, CardType.WILD_DRAW_FOUR)
    game.players[0].hand = [wd4, Card("red_2", Color.RED, CardType.NUMBER, 2)]
    p1_count_before = len(game.players[0].hand)

    game.play_card("p1", "wd4_1", chosen_color=Color.BLUE)
    assert game.phase == GamePhase.AWAITING_WD4_RESPONSE

    result = game.respond_to_wd4("p2", challenge=True)
    assert result == {"challenged": True, "guilty": True}
    assert len(game.players[0].hand) == (p1_count_before - 1) + 4
    assert game.current_player.id == "p2"  # p2 gets their turn

    # Case 2: Innocent (p2 has NO BLUE cards while active_color is BLUE)
    wd4_2 = Card("wd4_2", Color.WILD, CardType.WILD_DRAW_FOUR)
    game.players[1].hand = [wd4_2, Card("green_7", Color.GREEN, CardType.NUMBER, 7)]
    p3_count_before = len(game.players[2].hand)

    game.play_card("p2", "wd4_2", chosen_color=Color.YELLOW)
    result2 = game.respond_to_wd4("p3", challenge=True)
    assert result2 == {"challenged": True, "guilty": False}
    assert len(game.players[2].hand) == p3_count_before + 6
    assert game.current_player.id == "p1"  # p3 lost their turn


def test_uno_catch_penalty():
    game = UnoGame(rng=random.Random(7))
    game.add_player("p1", "Anurag")
    game.add_player("p2", "Aman")
    game.start_round()

    game.current_turn_index = 0
    game.active_color = Color.GREEN
    game.discard_pile = [Card("top", Color.GREEN, CardType.NUMBER, 1)]
    game.players[0].hand = [
        Card("g2", Color.GREEN, CardType.NUMBER, 2),
        Card("y9", Color.YELLOW, CardType.NUMBER, 9),
    ]

    # p1 plays down to 1 card without calling UNO
    game.play_card("p1", "g2")
    assert game.uno_vulnerable_player_id == "p1"

    game.catch_uno("p2", "p1")
    assert len(game.players[0].hand) == 3  # 1 + 2 penalty cards
    assert game.uno_vulnerable_player_id is None


def test_sanitized_state_hides_opponent_hands():
    game = UnoGame(rng=random.Random(9))
    game.add_player("p1", "Anurag")
    game.add_player("p2", "Aman")
    game.start_round()

    state = game.get_sanitized_state("p1")
    assert len(state["my_hand"]) == 7
    for p_info in state["players"]:
        assert "hand" not in p_info
        assert p_info["card_count"] == 7