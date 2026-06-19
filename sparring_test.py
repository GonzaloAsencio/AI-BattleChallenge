# ==========================================================================
# Sparring contra los 4 agentes oficiales. Correr en el notebook de Kaggle.
#
# Pegá esto en una celda NUEVA, DESPUÉS de escribir:
#   deck.csv, agent/__init__.py, agent/typhlosion_agent.py (versión TIPADA),
#   y los 4 archivos de sparring/ (__init__.py + los 4 *_agent.py).
#
# Mide el winrate de nuestro Typhlosion contra cada deck oficial, alternando
# quién va primero para no sesgar por la ventaja de turno.
# ==========================================================================
import os
import sys
import traceback
import collections

for _p in ["/kaggle/input/cg-lib/cg-lib", "/kaggle/input/cg-lib", "cg-lib", "."]:
    if os.path.exists(os.path.join(_p, "cg")):
        sys.path.insert(0, _p)
        break

from cg.game import battle_start, battle_select, battle_finish
from agent.typhlosion_agent import act, load_deck
from sparring import iono_agent, dragapult_agent, abomasnow_agent, lucario_agent

my_deck = load_deck("deck.csv")


def my_agent(obs: dict) -> list[int]:
    return act(obs, my_deck)


OPPONENTS = [
    ("Iono",      iono_agent.agent,      iono_agent.DECK),
    ("Dragapult", dragapult_agent.agent, dragapult_agent.DECK),
    ("Abomasnow", abomasnow_agent.agent, abomasnow_agent.DECK),
    ("Lucario",   lucario_agent.agent,   lucario_agent.DECK),
]


def play_one(deck0, deck1, agent0, agent1, max_steps=8000):
    """Devuelve (result, status). result = índice del jugador ganador, 2=empate, -1=sin fin."""
    obs, start = battle_start(deck0, deck1)
    if obs is None:
        return -1, f"start_fail(errorType={getattr(start, 'errorType', '?')})"
    agents = [agent0, agent1]
    for _ in range(max_steps):
        cur = obs.get("current") or {}
        if cur.get("result", -1) != -1:
            return cur["result"], "ok"
        sel = obs.get("select")
        if sel is None:
            return cur.get("result", -1), "sel_none"
        pi = cur.get("yourIndex", 0)
        choice = agents[pi](obs)
        obs = battle_select(choice)
    return (obs.get("current") or {}).get("result", -1), "max_steps"


GAMES_PER_SEAT = 10  # 10 como primero + 10 como segundo = 20 por oponente

print("=== Sparring: Ethan's Typhlosion vs agentes oficiales ===\n")
grand = collections.Counter()
for name, opp_agent, opp_deck in OPPONENTS:
    my_wins = opp_wins = draws = unfinished = crashes = 0
    for seat in range(2):  # 0: yo soy player0; 1: yo soy player1
        for _ in range(GAMES_PER_SEAT):
            try:
                if seat == 0:
                    result, status = play_one(my_deck, opp_deck, my_agent, opp_agent)
                    me, opp = 0, 1
                else:
                    result, status = play_one(opp_deck, my_deck, opp_agent, my_agent)
                    me, opp = 1, 0
                if result == me:
                    my_wins += 1
                elif result == opp:
                    opp_wins += 1
                elif result == 2:
                    draws += 1
                else:
                    unfinished += 1
            except Exception:
                crashes += 1
                traceback.print_exc()
            finally:
                try:
                    battle_finish()
                except Exception:
                    pass
    total = my_wins + opp_wins + draws + unfinished
    wr = (my_wins / total * 100) if total else 0
    grand["my"] += my_wins
    grand["opp"] += opp_wins
    grand["crash"] += crashes
    flag = "" if crashes == 0 else f"  [!] {crashes} CRASHES"
    print(f"  vs {name:<10}  WR {wr:5.0f}%  "
          f"(W {my_wins} / L {opp_wins} / D {draws} / U {unfinished}){flag}")

print("\n=== Total ===")
print(f"  Victorias Typhlosion : {grand['my']}")
print(f"  Victorias oficiales  : {grand['opp']}")
print(f"  Crashes              : {grand['crash']}")
if grand["crash"]:
    print("  [!] HAY CRASHES — revisar el traceback (probable bug en nuestro agente).")
