import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

from agent.heuristic_agent import act, load_deck

_deck = load_deck(os.path.join(os.path.dirname(__file__), "deck.csv"))


def agent(obs_dict: dict) -> list[int]:
    return act(obs_dict, _deck)
