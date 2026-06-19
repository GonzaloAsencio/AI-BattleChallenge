# ==========================================================================
# Smoke test para correr en el notebook de Kaggle (Linux, con cg-lib cargada).
# Pegá esto en una celda NUEVA, DESPUÉS de las celdas que escriben deck.csv,
# agent/__init__.py y agent/typhlosion_agent.py (la versión TIPADA nueva).
#
# Qué valida:
#   - El agente importa y corre sin crashear (atrapa errores de atributo/enum).
#   - Juega N partidas completas contra un agente random (mismo deck).
#   - Reporta winrate, empates y crashes. Random debería perder feo si todo anda.
# ==========================================================================
import os
import sys
import random
import traceback
import collections

# --- Asegurar que cg-lib esté en el path (ajustá el mount si hace falta) ---
for _p in ["/kaggle/input/cg-lib/cg-lib", "/kaggle/input/cg-lib", "cg-lib", "."]:
    if os.path.exists(os.path.join(_p, "cg")):
        sys.path.insert(0, _p)
        break

from cg.game import battle_start, battle_select, battle_finish
from agent.typhlosion_agent import act, load_deck

deck = load_deck("deck.csv")
assert len(deck) == 60, f"deck inválido: {len(deck)} cartas"


def my_agent(obs: dict) -> list[int]:
    return act(obs, deck)


def random_agent(obs: dict) -> list[int]:
    sel = obs.get("select")
    if sel is None:
        return []
    n = len(sel["option"])
    if n == 0:
        return []
    lo = max(int(sel.get("minCount", 1)), 0)
    hi = min(int(sel.get("maxCount", 1)), n)
    lo = min(lo, hi)
    k = random.randint(lo, hi)
    return random.sample(range(n), k)


def play_one(agent0, agent1, max_steps: int = 5000):
    """Devuelve (result, status). result: 0=p0 gana, 1=p1 gana, 2=empate, -1=sin fin."""
    obs, start = battle_start(deck, deck)
    if obs is None:
        return -1, f"battle_start falló (errorType={getattr(start, 'errorType', '?')})"
    agents = [agent0, agent1]
    for _ in range(max_steps):
        cur = obs.get("current") or {}
        if cur.get("result", -1) != -1:
            return cur["result"], "ok"
        sel = obs.get("select")
        if sel is None:
            return cur.get("result", -1), "select=None"
        pi = cur.get("yourIndex", 0)
        choice = agents[pi](obs)
        obs = battle_select(choice)
    return (obs.get("current") or {}).get("result", -1), "max_steps"


# --- Correr la tanda ------------------------------------------------------
N = 30
wins = collections.Counter()
crashes = 0
for g in range(N):
    try:
        result, status = play_one(my_agent, random_agent)
        wins[result] += 1
        if status not in ("ok", "select=None"):
            print(f"  juego {g}: status={status} result={result}")
    except Exception:
        crashes += 1
        print(f"  juego {g}: CRASH")
        traceback.print_exc()
    finally:
        try:
            battle_finish()
        except Exception:
            pass

print("\n=== Resultados (my_agent = player 0) ===")
print(f"  Victorias my_agent : {wins[0]}")
print(f"  Victorias random   : {wins[1]}")
print(f"  Empates            : {wins[2]}")
print(f"  Sin terminar (-1)  : {wins[-1]}")
print(f"  Crashes            : {crashes}")
wr = wins[0] / N * 100 if N else 0
print(f"\n  Winrate vs random  : {wr:.0f}%")
if crashes == 0 and wins[0] >= wins[1]:
    print("  OK: sin crashes y my_agent no pierde contra random. Cimiento sano.")
else:
    print("  REVISAR: hay crashes o my_agent pierde contra random.")
