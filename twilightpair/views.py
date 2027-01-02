"""Turns data into HTML. All external data goes through e() so it cannot run."""
from base64 import b64encode
from html import escape as e
from pathlib import Path

from . import config, i18n
from .i18n import tr

PLANTILLA = (Path(__file__).parent / "web" / "page.html").read_text(encoding="utf-8")

_PNG = (Path(__file__).parent / "assets" / "logo.png").read_bytes()
LOGO = "data:image/png;base64," + b64encode(_PNG).decode()  # embedded: no extra routes


def pagina(cuerpo, recarga=0):
    meta = f'<meta http-equiv="refresh" content="{recarga}">' if recarga else ""
    return PLANTILLA.replace('lang="es"', f'lang="{i18n.current}"').replace("__RECARGA__", meta).replace("__CUERPO__", cuerpo).replace("__LOGO__", LOGO)


def mensaje(titulo, texto="", recarga=0):
    return pagina(f"<h1>{e(tr(titulo))}</h1><p>{e(tr(texto))}</p>", recarga)


def formulario(nombre_pc, token, aviso=""):
    return pagina(f"""<h1>{tr('Connect your device')}</h1><p><b>{e(tr(aviso))}</b></p>
<ol><li>{tr('In Moonlight, add this PC:')} <code>{e(nombre_pc)}</code></li>
<li>{tr('Select it and remember the PIN. Keep the request open.')}</li>
<li>{tr('Come back here and send it.')}</li></ol>
<p><a href="twilightpair://pair?host={e(nombre_pc)}&amp;port={config.PUERTO}&amp;token={e(token)}">{tr('Open in the TwilightPair app (coming soon)')}</a></p>
<form method="post" action="/p/{e(token)}">
<input name="nombre" maxlength="30" required placeholder="{tr('New device name')}"
 aria-label="{tr('New device name')}">
<select name="tipo" required aria-label="{tr('Device type')}">
<option value="movil">{tr('Phone')}</option><option value="laptop">Laptop</option>
<option value="pc">{tr('Desktop PC')}</option></select>
<input name="pin" inputmode="numeric" pattern="[0-9]{{4}}" maxlength="4" required aria-label="PIN">
<button>{tr('Send PIN')}</button></form>""")


def panel_qr(qr, url):
    return pagina(f"""<h1>{tr('Scan or share the link')}</h1><img src="{qr}" alt="{tr('QR code')}">
<p><code id="enlace">{e(url)}</code></p>
<button type="button" onclick="const b=this;navigator.clipboard.writeText(document.getElementById('enlace').textContent)
.then(()=>{{b.textContent='{tr('Copied to clipboard')}';b.style.background='#1f7a45';clearTimeout(b.t);
b.t=setTimeout(()=>{{b.textContent='{tr('Copy link')}';b.style.background=''}},3000)}},
()=>b.textContent='{tr('Select and copy the text')}')">{tr('Copy link')}</button>
<p style="background:#3a3222;color:#f2c14e;border:1px solid #8a6d2a;border-radius:8px;padding:10px"><b>⚠ {tr('The other device must be connected to Tailscale.')}</b></p>""", recarga=10)


def _orden(secreto, accion, texto):
    return f"""<form method="post" action="/c/"><input type="hidden" name="secreto" value="{e(secreto)}">
<button name="accion" value="{accion}">{tr(texto)}</button></form>"""


def confianza(qr, url, secreto):
    if not url:
        return pagina(f"<h1>{tr('Trusted device')}</h1>" + _orden(secreto, "activar", 'Switch on the QR'), 5)
    return pagina(f"""<h1>{tr('Scan or share the link')}</h1><img src="{qr}" alt="{tr('QR code')}">
<p><code>{e(url)}</code></p>""" + _orden(secreto, "apagar", 'Switch off the QR'), 5)


def formulario_alta(token):
    return pagina(f"""<h1>{tr('Add this device as trusted')}</h1>
<form method="post" action="/alta/{e(token)}">
<input name="nombre" maxlength="30" required aria-label="{tr('New device name')}"
 placeholder="{tr('New device name')}"><button>{tr('Ask the PC')}</button></form>""")


def codigo_alta(codigo):
    return pagina(f"<h1>{tr('Confirm on the PC')}</h1><h1>{e(codigo)}</h1>", 2)


def panel_aprobar(s, secreto, accion="/", recarga=0):
    return pagina(f"""<h1>{tr('Pair this device?')}</h1>
<p>{e(s.nombre)}, {tr('with IP')} <code>{e(s.ip)}</code>. {tr('It will be able to control this PC.')} {tr('Its previous pairing will be replaced.')}</p>
<p>{tr('Approve only if you just sent the PIN.')}</p>
<form method="post" action="{accion}">
<input type="hidden" name="secreto" value="{e(secreto)}">
<input type="hidden" name="id" value="{e(s.id)}">
<button name="accion" value="aprobar">{tr('Approve')}</button>
<button name="accion" value="rechazar">{tr('Reject')}</button></form>""", recarga)


def asistente(estados, secreto, ocupado, aviso):
    ayuda = {
        ("tailscale", "parado"): "Open Tailscale and sign in.",
        ("sunshine", "parado"): (f"Pulsa Configurar {config.SISTEMA}." if config.LINUX
                                  else "Open it from the Start menu, or restart the PC."),
    }
    filas = ""
    for programa, estado in estados.items():
        extra = e(ayuda.get((programa, estado), ""))
        if estado == "falta" and not ocupado:
            extra = f'<button name="accion" value="{programa}">Install</button>'
        filas += f"<li><b>{programa.title()}</b>: {estado}<br>{extra}</li>"
    listo = set(estados.values()) == {"listo"}
    boton = '<button name="accion" value="continue">Continue</button>' if listo else ""
    if ocupado:
        aviso = f"Installing. Check the installer window and accept the {config.SISTEMA} prompts."
    nota = ('<p>If it is new, create your user in <a href="https://localhost:47990" '
            'target="_blank">Sunshine</a> before continuing.</p>')
    return pagina(f"""<h1>Prepare this PC</h1><p>{e(aviso)}</p>
<form method="post" action="/"><input type="hidden" name="secreto" value="{e(secreto)}">
<ul>{filas}</ul>{boton}
<p><button name="accion" value="setup">Configurar {config.SISTEMA}</button><br>
Needs admin: opens the firewall for the app and makes services start automatically.</p></form>{nota}""", recarga=4)
