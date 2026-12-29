"""Una copia del kit para probar la ventana sin tocar el de verdad. Los instaladores son enlaces: no ocupan nada (mismo disco)."""
import os, shutil
from pathlib import Path


def copia(real, vista=True):
    real, T = Path(real), Path(__file__).parent / f"_copia {os.getpid()}"
    shutil.copytree(real / "datos", T / "datos"); (T / "programas").mkdir()
    for x in (real / "programas").iterdir(): os.link(x, T / "programas" / x.name)
    if vista: (T / "datos/bienvenida vista.txt").write_text("")
    return T
