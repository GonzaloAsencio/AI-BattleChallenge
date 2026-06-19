import os
import sys

try:
    _dir = os.path.dirname(os.path.abspath(__file__))
except NameError:
    for _dir in ["/kaggle_simulations/agent", "/kaggle/working", "."]:
        if os.path.exists(os.path.join(_dir, "deck.csv")):
            break
sys.path.insert(0, _dir)

from agent.typhlosion_agent import act, load_deck

_deck = load_deck(os.path.join(_dir, "deck.csv"))


def agent(obs_dict: dict) -> list[int]:
    return act(obs_dict, _deck)
