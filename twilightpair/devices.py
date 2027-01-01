"""Recognizes the previous pairings of ONE device without touching the others."""


import re

TIPOS = {"movil": 'Phone', "laptop": "Laptop", "pc": 'Desktop PC'}
_MARCA = re.compile(r" \[Twilight ([0-9a-fA-F.:]+)(?: (\w+))?\]$")


def partes(nombre):
    """(name without tag, ip, type). Unknown parts stay empty."""
    nombre = nombre or ""
    m = _MARCA.search(nombre)
    if not m:
        return nombre or "(sin nombre)", "", ""
    return nombre[:m.start()], m[1], m[2] if m[2] in TIPOS else ""


def etiqueta(nombre, ip, tipo=""):
    # Moonlight on Android is always called "roth": the Tailscale IP is what
    # tells one phone from another, so we store it inside the name.
    return f"{nombre} [Twilight {ip}{' ' + tipo if tipo in TIPOS else ''}]"


def limpiar(nombre):
    """Removes odd characters and brackets (reserved for our tag)."""
    texto = "".join(c for c in nombre if c.isprintable() and c not in "[]")
    return " ".join(texto.split())[:30]


def visible(nombre):
    """For the list: "My phone [Twilight 100.1.2.3]" -> "My phone · 100.1.2.3"."""
    if not nombre:
        return "(sin nombre)"
    return nombre.replace(" [Twilight ", " · ").removesuffix("]")


def antiguos(clientes, ip):
    return [c for c in clientes if partes(c.get("name"))[1] == ip]


def borrar_antiguos(sunshine, ip):
    for cliente in antiguos(sunshine.clientes(), ip):
        sunshine.desemparejar(cliente["uuid"])
