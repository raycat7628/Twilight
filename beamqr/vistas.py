"""Convierte datos en HTML. Todo dato externo pasa por e() para que no se ejecute."""
from base64 import b64encode
from html import escape as e
from pathlib import Path

from . import config, idiomas
from .idiomas import tr

PLANTILLA = (Path(__file__).parent / "web" / "pagina.html").read_text(encoding="utf-8")

_PNG = (Path(__file__).parent / "recursos" / "logo.png").read_bytes()
LOGO = "data:image/png;base64," + b64encode(_PNG).decode()  # incrustado: sin rutas extra


def pagina(cuerpo, recarga=0):
    meta = f'<meta http-equiv="refresh" content="{recarga}">' if recarga else ""
    return PLANTILLA.replace('lang="es"', f'lang="{idiomas.actual}"').replace("__RECARGA__", meta).replace("__CUERPO__", cuerpo).replace("__LOGO__", LOGO)


def mensaje(titulo, texto="", recarga=0):
    return pagina(f"<h1>{e(tr(titulo))}</h1><p>{e(tr(texto))}</p>", recarga)


def formulario(nombre_pc, token, aviso=""):
    return pagina(f"""<h1>{tr('Conecta tu dispositivo')}</h1><p><b>{e(tr(aviso))}</b></p>
<ol><li>{tr('En Moonlight, añade este PC:')} <code>{e(nombre_pc)}</code></li>
<li>{tr('Selecciónalo y memoriza el PIN. Deja la solicitud abierta.')}</li>
<li>{tr('Vuelve aquí y envíalo.')}</li></ol>
<form method="post" action="/p/{e(token)}">
<input name="nombre" maxlength="30" required placeholder="{tr('Nombre del nuevo dispositivo')}"
 aria-label="{tr('Nombre del nuevo dispositivo')}">
<select name="tipo" required aria-label="{tr('Tipo de dispositivo')}">
<option value="movil">{tr('Móvil')}</option><option value="laptop">Laptop</option>
<option value="pc">{tr('PC de escritorio')}</option></select>
<input name="pin" inputmode="numeric" pattern="[0-9]{{4}}" maxlength="4" required aria-label="PIN">
<button>{tr('Enviar PIN')}</button></form>""")


def panel_qr(qr, url):
    return pagina(f"""<h1>{tr('Escanea o comparte el enlace')}</h1><img src="{qr}" alt="{tr('Código QR')}">
<p><code id="enlace">{e(url)}</code></p>
<button type="button" onclick="navigator.clipboard.writeText(document.getElementById('enlace').textContent)
.then(()=>this.textContent='{tr("Enlace copiado")}',()=>this.textContent='{tr("Selecciona y copia el texto")}')">{tr('Copiar enlace')}</button>
<p>{tr('El otro dispositivo necesita Tailscale con acceso a este PC.')}</p>""", recarga=4)


def panel_aprobar(s, secreto):
    return pagina(f"""<h1>{tr('¿Emparejar este dispositivo?')}</h1>
<p>{e(s.nombre)}, {tr('con IP')} <code>{e(s.ip)}</code>. {tr('Podrá controlar este PC.')} {tr('Se sustituirá su emparejamiento anterior.')}</p>
<p>{tr('Aprueba solo si acabas de enviar tú el PIN.')}</p>
<form method="post" action="/">
<input type="hidden" name="secreto" value="{e(secreto)}">
<input type="hidden" name="id" value="{e(s.id)}">
<button name="accion" value="aprobar">{tr('Aprobar')}</button>
<button name="accion" value="rechazar">{tr('Rechazar')}</button></form>""")


def asistente(estados, secreto, ocupado, aviso):
    ayuda = {
        ("tailscale", "parado"): "Abre Tailscale e inicia sesión.",
        ("sunshine", "parado"): (f"Pulsa Configurar {config.SISTEMA}." if config.LINUX
                                  else "Ábrelo desde el menú Inicio, o reinicia el PC."),
    }
    filas = ""
    for programa, estado in estados.items():
        extra = e(ayuda.get((programa, estado), ""))
        if estado == "falta" and not ocupado:
            extra = f'<button name="accion" value="{programa}">Instalar</button>'
        filas += f"<li><b>{programa.title()}</b>: {estado}<br>{extra}</li>"
    listo = set(estados.values()) == {"listo"}
    boton = '<button name="accion" value="continuar">Continuar</button>' if listo else ""
    if ocupado:
        aviso = f"Instalando. Mira la ventana de instalación y acepta los avisos de {config.SISTEMA}."
    nota = ('<p>Si es nuevo, crea tu usuario en <a href="https://localhost:47990" '
            'target="_blank">Sunshine</a> antes de continuar.</p>')
    return pagina(f"""<h1>Preparar este PC</h1><p>{e(aviso)}</p>
<form method="post" action="/"><input type="hidden" name="secreto" value="{e(secreto)}">
<ul>{filas}</ul>{boton}
<p><button name="accion" value="configurar">Configurar {config.SISTEMA}</button><br>
Pide administrador: abre el cortafuegos a TwilightPair y deja los servicios en arranque automático.</p></form>{nota}""", recarga=4)
