import os, sys, glob, traceback, collections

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

spar_parent = None
for p in glob.glob("/kaggle/input/**/sparring/iono_agent.py", recursive=True):
    spar_parent = os.path.dirname(os.path.dirname(p))
    break
assert spar_parent, "No encontre sparring/ (subiste el dataset sparring?)"

sys.path.insert(0, proj)
sys.path.insert(0, spar_parent)
sys.path.insert(0, cg_root)
os.chdir(proj)
print("cg     :", cg_root)
print("proj   :", proj)
print("sparring:", spar_parent)

from cg.game import battle_start, battle_select, battle_finish
from agent.typhlosion_agent import act, load_deck
from sparring import iono_agent, dragapult_agent, abomasnow_agent, lucario_agent

my_deck = load_deck(os.path.join(proj, "deck.csv"))
assert len(my_deck) == 60


def my_agent(obs):
    return act(obs, my_deck)


OPPONENTS = [
    ("Iono", iono_agent.agent, iono_agent.DECK),
    ("Dragapult", dragapult_agent.agent, dragapult_agent.DECK),
    ("Abomasnow", abomasnow_agent.agent, abomasnow_agent.DECK),
    ("Lucario", lucario_agent.agent, lucario_agent.DECK),
]


def play_one(deck0, deck1, agent0, agent1, max_steps=8000):
    obs, start = battle_start(deck0, deck1)
    if obs is None:
        return -1, "start_fail"
    agents = [agent0, agent1]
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


GAMES_PER_SEAT = 5
print("")
print("=== Sparring: Typhlosion vs oficiales (" + str(GAMES_PER_SEAT * 2) + " por rival) ===")
tot_my = tot_opp = tot_crash = 0
for name, opp_agent, opp_deck in OPPONENTS:
    my_wins = opp_wins = draws = unfinished = crashes = 0
    for seat in range(2):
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
    wr = (my_wins * 100.0 / total) if total else 0
    tot_my += my_wins
    tot_opp += opp_wins
    tot_crash += crashes
    flag = "" if crashes == 0 else ("  [!] " + str(crashes) + " CRASHES")
    print("  vs %-10s WR %3.0f%%  (W %d / L %d / D %d / U %d)%s"
          % (name, wr, my_wins, opp_wins, draws, unfinished, flag))

print("")
print("=== Total ===")
print("Gana Typhlosion:", tot_my)
print("Gana oficiales :", tot_opp)
print("Crashes        :", tot_crash)
if tot_crash:
    print("[!] HAY CRASHES — copiame el traceback de arriba.")
