"""Abre dist\\KitWindows.exe solo, en una carpeta vacía, como quien acaba de descargarlo. Uso: abrir_exe.py <carpeta para la foto>"""
import ctypes, shutil, subprocess, sys, tempfile, time
from ctypes import wintypes
from pathlib import Path
from PIL import ImageGrab
R = Path(__file__).parent.parent; T = Path(tempfile.mkdtemp(prefix="kit nuevo ")); shutil.copy(R / "dist/KitWindows.exe", T)
u = ctypes.windll.user32; ctypes.windll.shcore.SetProcessDpiAwareness(1); t = time.time(); p = subprocess.Popen([T / "KitWindows.exe"]); hijo = 0
while not hijo and time.time() - t < 20:    # el .exe abre otro proceso, que es el de la ventana
    r = subprocess.run(["powershell", "-NoProfile", "-Command", f"(Get-CimInstance Win32_Process -Filter 'ParentProcessId={p.pid}').ProcessId"], capture_output=True, text=True).stdout.split(); hijo = int(r[0]) if r else 0
def ventanas():
    res = []; F = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def una(h, _):
        d = wintypes.DWORD(); u.GetWindowThreadProcessId(h, ctypes.byref(d)); b = ctypes.create_unicode_buffer(99); u.GetWindowTextW(h, b, 99)
        if d.value == hijo and u.IsWindowVisible(h) and b.value: res.append((h, b.value))
        return True
    u.EnumWindows(F(una), 0); return dict((b, a) for a, b in res)
while len(ventanas()) < 2 and time.time() - t < 25: time.sleep(.1)
v = ventanas(); print("abre en", round(time.time() - t, 1), "s:", list(v)); time.sleep(.6)
for i, h in enumerate(v.values()): ImageGrab.grab(window=h).save(f"{sys.argv[1]}/exe_nuevo_{i}.png")    # sin ponerla delante
for n in [x for x in v if x != "Kit de Windows"] + ["Kit de Windows"]: u.PostMessageW(v[n], 0x10, 0, 0); time.sleep(.5)
print("se cierra bien:", p.wait(10) == 0, sorted(str(x.relative_to(T)) for x in T.rglob("*"))); shutil.rmtree(T)
