"""Reconoce los emparejamientos anteriores de UN móvil, sin tocar los demás."""


import re

TIPOS = {"movil": "Móvil", "laptop": "Laptop", "pc": "PC de escritorio"}
_MARCA = re.compile(r" \[Twilight ([0-9a-fA-F.:]+)(?: (\w+))?\]$")


def partes(nombre):
    """(nombre sin marca, ip, tipo). Lo que no se sepa queda vacío."""
    nombre = nombre or ""
    m = _MARCA.search(nombre)
    if not m:
        return nombre or "(sin nombre)", "", ""
    return nombre[:m.start()], m[1], m[2] if m[2] in TIPOS else ""


def etiqueta(nombre, ip, tipo=""):
    # Moonlight en Android se llama siempre "roth": la IP de Tailscale es lo que
    # distingue un móvil de otro, así que la guardamos dentro del nombre.
    return f"{nombre} [Twilight {ip}{' ' + tipo if tipo in TIPOS else ''}]"


def limpiar(nombre):
    """Quita caracteres raros y corchetes (reservados para nuestra marca)."""
    texto = "".join(c for c in nombre if c.isprintable() and c not in "[]")
    return " ".join(texto.split())[:30]


def visible(nombre):
    """Para la lista: "Mi móvil [Twilight 100.1.2.3]" -> "Mi móvil · 100.1.2.3"."""
    if not nombre:
        return "(sin nombre)"
    return nombre.replace(" [Twilight ", " · ").removesuffix("]")


def antiguos(clientes, ip):
    return [c for c in clientes if partes(c.get("name"))[1] == ip]


def borrar_antiguos(sunshine, ip):
    for cliente in antiguos(sunshine.clientes(), ip):
        sunshine.desemparejar(cliente["uuid"])
