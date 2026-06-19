# ==========================================================================
# CELDA ÚNICA para correr el sparring desde un Kaggle Dataset.
#
# Requisitos previos en el notebook (panel derecho -> Add Input):
#   1. El dataset con la cg-lib (el que ya usabas).
#   2. Un dataset con ESTE repo subido (carpeta AI-BattleChallenge con
#      agent/, sparring/, deck.csv, sparring_test.py).
#
# No copia ningún archivo: descubre las rutas solo y corre el sparring.
# Pegá todo esto en una celda y ejecutá.
# ==========================================================================
import os
import sys
import glob

# --- 1) Ubicar la cg-lib (busca cg/api.py en cualquier input) -------------
_cg_root = None
for _p in glob.glob("/kaggle/input/**/cg/api.py", recursive=True):
    _cg_root = os.path.dirname(os.path.dirname(_p))  # carpeta que contiene cg/
    break
if _cg_root is None:
    raise RuntimeError("No encontré la cg-lib. Agregá el dataset de cg-lib (Add Input).")
sys.path.insert(0, _cg_root)
print("cg-lib en:", _cg_root)

# --- 2) Ubicar el proyecto (busca agent/typhlosion_agent.py) --------------
_proj = None
for _p in glob.glob("/kaggle/input/**/agent/typhlosion_agent.py", recursive=True):
    _proj = os.path.dirname(os.path.dirname(_p))  # carpeta raíz del repo
    break
if _proj is None:
    raise RuntimeError("No encontré el proyecto. Subí el repo como dataset y agregalo (Add Input).")
sys.path.insert(0, _proj)
os.chdir(_proj)  # para que load_deck('deck.csv') resuelva
print("proyecto en:", _proj)

# --- 3) Verificación rápida antes de jugar --------------------------------
assert os.path.exists("deck.csv"), "Falta deck.csv en la raíz del proyecto"
assert os.path.exists("sparring_test.py"), "Falta sparring_test.py"
assert os.path.exists("sparring/lucario_agent.py"), "Falta la carpeta sparring/"

# --- 4) Correr el sparring (re-ejecuta el runner cada vez) -----------------
with open(os.path.join(_proj, "sparring_test.py"), "r", encoding="utf-8") as _f:
    exec(compile(_f.read(), "sparring_test.py", "exec"))
