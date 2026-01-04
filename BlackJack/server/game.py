import random
from .models import Card

class Player:
    def __init__(self, name, ws):
        self.name = name
        self.ws = ws
        self.hand = []
        self.stand = False
        self.bust = False

    def reset(self):
        self.hand = []
        self.stand = False
        self.bust = False

class Game:
    def __init__(self):
        self.players = []
        self.dealer = []
        self.turn = 0
        self.started = False
        self.finished = False
        self.deck = self.create_deck()

    def create_deck(self):
        suits = ["♠", "♥", "♦", "♣"]
        values = ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"]
        deck = [Card(v, s) for s in suits for v in values]
        random.shuffle(deck)
        return deck

    def draw(self):
        if len(self.deck) < 10:
            self.deck = self.create_deck()
        return self.deck.pop()

    def score(self, hand):
        score = sum(c.points() for c in hand)
        aces = sum(1 for c in hand if c.value == "A")
        while score > 21 and aces:
            score -= 10
            aces -= 1
        return score

    def is_blackjack(self, hand):
        return len(hand) == 2 and self.score(hand) == 21

    def check_initial_blackjacks(self):
        changed = False
        while self.turn < len(self.players):
            player = self.players[self.turn]
            if self.is_blackjack(player.hand):
                player.stand = True
                changed = True
                self.next_turn()
            else:
                break
        return changed

    def calculate_results(self):
        results = {}
        dealer_score = self.score(self.dealer)
        dealer_bust = dealer_score > 21

        for p in self.players:
            player_score = self.score(p.hand)
            player_bust = player_score > 21 or p.bust

            if self.is_blackjack(p.hand):
                results[p.name] = "blackjack"
            elif player_bust:
                results[p.name] = "lose"
            elif dealer_bust or player_score > dealer_score:
                results[p.name] = "win"
            elif player_score == dealer_score:
                results[p.name] = "tie"
            else:
                results[p.name] = "lose"

        return results

    def is_soft_17(self, hand):
        # Soft 17: punteggio 17 con almeno un Asso contato come 11
        raw_score = sum(c.points() for c in hand)
        aces = sum(1 for c in hand if c.value == "A")
        adjusted_score = self.score(hand)
        return adjusted_score == 17 and (raw_score - adjusted_score) == 0 and aces > 0

    def dealer_play(self):
        # Dealer hits on soft 17 (regola casinò standard)
        while self.score(self.dealer) < 17 or (self.score(self.dealer) == 17 and self.is_soft_17(self.dealer)):
            self.dealer.append(self.draw())

    def next_turn(self):
        self.turn += 1
        if self.turn >= len(self.players):
            self.finished = True

    def reset_game(self):
        for player in self.players:
            player.reset()

        self.dealer = []
        self.deck = self.create_deck()

        for player in self.players:
            player.hand.append(self.draw())
            player.hand.append(self.draw())

        self.dealer.append(self.draw())
        self.dealer.append(self.draw())

        self.turn = 0
        self.started = True
        self.finished = False

        self.check_initial_blackjacks()