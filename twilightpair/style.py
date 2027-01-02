"""Colors, style sheet and window icons in one place."""
from pathlib import Path

from PySide6.QtCore import QByteArray, Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

ICONS = {"actualizar": "update", "candado": "lock", "emparejar": "devices",
         "engranaje": "gear", "usuario": "user"}
RECURSOS = Path(__file__).parent / "assets"
TEXTO, SUAVE, VERDE, ROJO = "#e8eaee", "#9aa0ab", "#4ade80", "#f87171"

HOJA = f"""
QWidget {{ color: {TEXTO}; font-family: "Ubuntu", "Segoe UI", sans-serif; font-size: 14px; }}
QMainWindow, QDialog, #fondo {{ background: #17191d; }}
#cabecera {{ background: #1e2025; border-bottom: 1px solid #33363e; }}
#tarjeta {{ background: #22252b; border: 1px solid #393d47; border-radius: 10px; }}
#fila, #campo, #ficha {{ background: #282b32; border: 1px solid #3d414c; border-radius: 8px; }}
QLabel {{ background: transparent; }}
#titulo {{ font-size: 28px; font-weight: bold; }}
#seccion {{ font-size: 20px; font-weight: 500; }}
#suave {{ color: {SUAVE}; font-size: 13px; }}
#verde, #gris {{ border-radius: 9px; padding: 5px 10px; font-size: 13px; }}
#verde {{ background: #17352a; color: {VERDE}; }}
#gris {{ background: #30333b; color: {SUAVE}; }}
QLineEdit {{ background: transparent; border: none; padding: 9px 0; }}
QPushButton {{ background: #2d3038; border: 1px solid #454956; border-radius: 7px; padding: 10px 14px; }}
QPushButton:hover {{ background: #383c46; }}
QPushButton:focus {{ border-color: #8b93a7; }}
QPushButton:disabled {{ color: #6d717c; }}
QPushButton#peligro {{ background: #3a2327; border-color: #7a353c; color: {ROJO}; }}
QPushButton#peligro:hover {{ background: #4a292f; }}
QPushButton#copiado {{ background: #1f3d2b; border-color: #4ade80; color: #4ade80; }}
QLabel#alerta {{ background: #3a3222; border: 1px solid #8a6d2a; border-radius: 8px;
    color: #f2c14e; padding: 10px; font-weight: bold; }}
QPushButton#aviso {{ background: #3a3222; border-color: #8a6d2a; color: #f2c14e; }}
QPushButton#hecho {{ color: #4ade80; }}
QMenu {{ background: #2d3038; border: 1px solid #454956; border-radius: 8px; padding: 4px; }}
QMenu::item {{ padding: 8px 24px; border-radius: 5px; }}
QMenu::item:selected {{ background: #454956; }}
QPushButton#plano {{ background: transparent; border: none; padding: 4px; }}
QScrollArea, #lista {{ background: transparent; border: none; }}
"""

# Simple strokes on a 24x24 grid.
TRAZOS = {
    "usuario": '<circle cx="12" cy="8" r="4"/><path d="M5 21c0-9 14-9 14 0"/>',
    "candado": '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V8a4 4 0 018 0v3"/>',
    "copiar": '<rect x="9" y="9" width="11" height="11" rx="2"/><path d="M5 15V5a1 1 0 011-1h10"/>',
    "ojo": '<path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
    "actualizar": '<path d="M20 8A9 9 0 004 9M4 4v5h5M4 16a9 9 0 0016-1M20 20v-5h-5"/>',
    "movil": '<rect x="7" y="3" width="10" height="18" rx="2"/>',
    "laptop": '<rect x="5" y="5" width="14" height="10" rx="1"/><path d="M2 19h20"/>',
    "pc": '<rect x="3" y="4" width="18" height="12" rx="1"/><path d="M9 20h6M12 16v4"/>',
    "dispositivo": '<rect x="3" y="5" width="12" height="11" rx="1"/><rect x="16" y="9" width="6" height="11" rx="1"/>',
    "papelera": '<path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13M10 11v6M14 11v6"/>',
    "mas": '<path d="M12 5v14M5 12h14"/>',
    "cerrar": '<path d="M6 6l12 12M18 6L6 18"/>',
}


def dibujo(nombre, color=TEXTO, tam=20):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{color}" '
           f'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{TRAZOS[nombre]}</svg>')
    mapa = QPixmap(tam * 2, tam * 2)  # double size for HiDPI screens
    mapa.fill(Qt.transparent)
    pintor = QPainter(mapa)
    QSvgRenderer(QByteArray(svg.encode())).render(pintor)
    pintor.end()
    mapa.setDevicePixelRatio(2)
    return mapa


def icono(nombre, color=TEXTO):
    if nombre in TRAZOS:
        return QIcon(dibujo(nombre, color))
    # If assets/linux.png (high resolution) exists, it replaces the small icon.
    propio = RECURSOS / f"{nombre}.png"
    return QIcon(str(propio if nombre == "linux" and propio.is_file() else RECURSOS / f"icon_{ICONS.get(nombre, nombre)}.png"))
