# ==========================================================================
# CELDA para ARMAR submission.tar.gz correctamente. Correr en Kaggle.
#
# Requisitos (panel derecho -> Add Input):
#   1. Dataset cg-lib (el que ya usabas).
#   2. Tu dataset typhlosion-agent (el repo que subiste).
#
# Arma el tar con TODO en la raíz: main.py, deck.csv, cg/, agent/.
# (main.py en la raíz = lo que pedía el error; cg/ = lo necesita el agente nuevo.)
# ==========================================================================
import os
import glob
import shutil
import tarfile

STAGE = "/kaggle/working/_submission"
shutil.rmtree(STAGE, ignore_errors=True)
os.makedirs(os.path.join(STAGE, "agent"), exist_ok=True)

# --- 1) Ubicar la carpeta cg (de la cg-lib) -------------------------------
cg_dir = None
for p in glob.glob("/kaggle/input/**/cg/api.py", recursive=True):
    cg_dir = os.path.dirname(p)
    break
assert cg_dir, "No encontré cg-lib. Agregá el dataset cg-lib (Add Input)."
shutil.copytree(cg_dir, os.path.join(STAGE, "cg"))

# --- 2) Ubicar el proyecto (agent nuevo + deck.csv) -----------------------
proj = None
for p in glob.glob("/kaggle/input/**/agent/typhlosion_agent.py", recursive=True):
    proj = os.path.dirname(os.path.dirname(p))
    break
assert proj, "No encontré el proyecto. Agregá tu dataset typhlosion-agent (Add Input)."

shutil.copy(os.path.join(proj, "main.py"),                  os.path.join(STAGE, "main.py"))
shutil.copy(os.path.join(proj, "deck.csv"),                 os.path.join(STAGE, "deck.csv"))
shutil.copy(os.path.join(proj, "agent", "__init__.py"),     os.path.join(STAGE, "agent", "__init__.py"))
shutil.copy(os.path.join(proj, "agent", "typhlosion_agent.py"), os.path.join(STAGE, "agent", "typhlosion_agent.py"))

# --- 3) Empaquetar con TODO en la raíz ------------------------------------
out = "/kaggle/working/submission.tar.gz"
if os.path.exists(out):
    os.remove(out)
with tarfile.open(out, "w:gz") as tar:
    for name in ["main.py", "deck.csv", "cg", "agent"]:
        tar.add(os.path.join(STAGE, name), arcname=name)

# --- 4) Verificar que main.py esté en la raíz -----------------------------
print("Contenido del tar (primeros niveles):")
roots = set()
with tarfile.open(out) as tar:
    for m in tar.getmembers():
        roots.add(m.name.split("/")[0])
        if m.name in ("main.py", "deck.csv"):
            print("  RAIZ:", m.name)
print("Carpetas/archivos en la raíz:", sorted(roots))
assert "main.py" in roots, "ERROR: main.py NO quedó en la raíz"
assert "cg" in roots, "ERROR: falta cg en el tar"
print("\nOK -> /kaggle/working/submission.tar.gz listo para subir.")
