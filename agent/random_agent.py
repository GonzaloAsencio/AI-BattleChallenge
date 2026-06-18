import random


def load_deck(path: str = "deck.csv") -> list[int]:
    with open(path) as f:
        return [int(line.strip()) for line in f if line.strip()]


def act(obs: dict, deck: list[int]) -> list[int]:
    if obs["select"] is None:
        return deck
    options = obs["select"]["option"]
    count = obs["select"]["maxCount"]
    return random.sample(list(range(len(options))), count)
