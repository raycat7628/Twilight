"""What winget and PowerShell do on Windows. Anything needing permission is shown in a terminal."""
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

from . import i18n
from .i18n import tr

GUION = Path(__file__).with_name("system.sh")

# (terminal, arguments before the command)
TERMINALES = (("konsole", ["-e"]), ("gnome-terminal", ["--wait", "--"]), ("ptyxis", ["--"]),
              ("kgx", ["--"]), ("xfce4-terminal", ["-x"]), ("kitty", []), ("alacritty", ["-e"]),
              ("foot", []), ("x-terminal-emulator", ["-e"]), ("xterm", ["-e"]))

# The terminal leaves the result in a file ($1): not all of them return the exit code.
ENVOLTORIO = ('f=$1; shift; r=1; trap \'echo $r > "$f"\' EXIT; bash "$@"; r=$?; '
              'echo $r > "$f"; trap - EXIT; [ "$TW_LANG" = es ] && m="Pulsa Intro para cerrar" || m="Press Enter to close"; read -rp "$m"')


def en_terminal(*argumentos, espera=3600):
    """Runs system.sh in a window and returns True if it finished well."""
    for nombre, previos in TERMINALES:
        if shutil.which(nombre):
            break
    else:
        print(f"{tr('No terminal found. Run this manually')}: bash {GUION} {' '.join(argumentos)}")
        return False
    with tempfile.TemporaryDirectory() as carpeta:
        resultado = Path(carpeta) / "codigo"
        proceso = subprocess.Popen([nombre, *previos, "bash", "-c", f"export TW_LANG={i18n.current}; " + ENVOLTORIO, "twilight",
                                    str(resultado), str(GUION), *argumentos])
        limite = time.monotonic() + espera
        while time.monotonic() < limite:
            if resultado.is_file() and (texto := resultado.read_text().strip()):
                return texto == "0"
            if proceso.poll() not in (None, 0):
                return False
            time.sleep(0.5)
    return False


def instalar(programa):
    return en_terminal("install", programa)


def actualizar():
    return en_terminal("update")


def configurar(puerto):
    return en_terminal("setup", str(int(puerto)))


def iniciar_sesion():
    return en_terminal("login")


def hay_actualizacion(ejecutar=subprocess.run):
    """True or False; None if it could not be checked."""
    opciones = dict(capture_output=True, encoding="utf-8", errors="replace", timeout=60)
    try:
        if shutil.which("pacman"):
            r = ejecutar(["checkupdates"], **opciones)
            if r.returncode not in (0, 2):  # 2 = nothing to update
                return None
            return any(linea.startswith("sunshine ") for linea in r.stdout.splitlines())
        # Uses the lists apt already has: reading them needs no permission.
        r = ejecutar(["env", "LC_ALL=C", "apt-cache", "policy", "sunshine"], **opciones)
    except (OSError, subprocess.SubprocessError):
        return None
    datos = dict(l.strip().split(": ", 1) for l in r.stdout.splitlines() if ": " in l)
    instalada, candidata = datos.get("Installed"), datos.get("Candidate")
    if not instalada or instalada == "(none)":
        return None
    return instalada != candidata
