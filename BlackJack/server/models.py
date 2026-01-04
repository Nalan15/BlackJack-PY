class Card:
    def __init__(self, value, suit):
        self.value = value
        self.suit = suit

    def points(self):
        if self.value in ["J", "Q", "K"]:
            return 10
        if self.value == "A":
            return 11
        return int(self.value)

    def __str__(self):
        return f"{self.value}{self.suit}"
