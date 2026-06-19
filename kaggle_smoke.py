import os, sys, glob, random, traceback, collections

cg_root = None
for pat in ["/kaggle/input/**/sample_submission/cg/api.py", "/kaggle/input/**/cg/api.py"]:
    for p in glob.glob(pat, recursive=True):
        cg_root = os.path.dirname(os.path.dirname(p))
        break
    if cg_root:
        break
assert cg_root, "No encontre cg"

proj = None
for p in glob.glob("/kaggle/input/**/agent/typhlosion_agent.py", recursive=True):
    proj = os.path.dirname(os.path.dirname(p))
    break
assert proj, "No encontre agent/typhlosion_agent.py"

sys.path.insert(0, proj)
sys.path.insert(0, cg_root)
os.chdir(proj)
print("cg  :", cg_root)
print("proj:", proj)

from cg.game import battle_start, battle_select, battle_finish
from agent.typhlosion_agent import act, load_deck

deck = load_deck(os.path.join(proj, "deck.csv"))
assert len(deck) == 60, "deck = %d" % len(deck)


def my_agent(obs):
    return act(obs, deck)


def random_agent(obs):
    sel = obs.get("select")
    if sel is None:
        return []
    n = len(sel["option"])
    if n == 0:
        return []
    lo = max(int(sel.get("minCount", 1)), 0)
    hi = min(int(sel.get("maxCount", 1)), n)
    lo = min(lo, hi)
    return random.sample(range(n), random.randint(lo, hi))


def play_one(a0, a1, max_steps=8000):
    obs, start = battle_start(deck, deck)
    if obs is None:
        return -1, "start_fail"
    agents = [a0, a1]
    for _ in range(max_steps):
        cur = obs.get("current") or {}
        if cur.get("result", -1) != -1:
            return cur["result"], "ok"
        sel = obs.get("select")
        if sel is None:
            return cur.get("result", -1), "sel_none"
        pi = cur.get("yourIndex", 0)
        obs = battle_select(agents[pi](obs))
    return (obs.get("current") or {}).get("result", -1), "max_steps"


N = 20
wins = collections.Counter()
crashes = 0
for g in range(N):
    try:
        r, s = play_one(my_agent, random_agent)
        wins[r] += 1
    except Exception:
        crashes += 1
        traceback.print_exc()
    finally:
        try:
            battle_finish()
        except Exception:
            pass

print("")
print("=== Typhlosion (p0) vs Random (p1) ===")
print("Gana Typhlosion:", wins[0])
print("Gana Random    :", wins[1])
print("Empates        :", wins[2])
print("Crashes        :", crashes)
if crashes == 0 and wins[0] >= wins[1]:
    print("OK: no crashea y le gana a random. La submission deberia funcionar.")
else:
    print("REVISAR: hay crashes o pierde con random.")
