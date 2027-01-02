"""The "Control Panel" window (Qt), the same on Windows and Linux."""
import errno
import getpass
import io
import os
import shutil
import subprocess
import sys
import threading
import time
import webbrowser

import segno
from PySide6.QtCore import QObject, QTimer, Qt, Signal
from PySide6.QtGui import QColor, QIcon, QPalette, QPixmap
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import (QApplication, QCheckBox, QDialog, QFrame, QHBoxLayout, QLabel, QMenu, QLineEdit,
                               QMainWindow, QMessageBox, QPushButton, QScrollArea, QVBoxLayout,
                               QWidget)

from .advanced import AdvancedDialog
from .guest_window import Guests
from . import sunshine_updates, app_updater, config, elevation, guide, i18n, installer, linux, keystore, system_check, tailscale
from .devices import TIPOS, partes
from .i18n import tr
from .style import HOJA, RECURSOS, ROJO, SUAVE, dibujo, icono
from .server import crear_servidores
from .trusted import Alta, Confianza
from .session import Sesion
from .sunshine import ErrorSunshine, Sunshine

CONSOLA = getattr(subprocess, "CREATE_NEW_CONSOLE", 0)
NOMBRE_LISTO = {"tailscale": 'Connected (Ready)', "sunshine": 'Running (Ready)'}


def caja(tipo=QVBoxLayout, nombre="", margen=0, hueco=10):
    marco = QFrame()
    marco.setObjectName(nombre)
    orden = tipo(marco)
    orden.setContentsMargins(margen, margen, margen, margen)
    orden.setSpacing(hueco)
    return marco, orden


def poner(pieza, original):
    """Writes the translated text and remembers the original to switch languages later."""
    pieza.setProperty("es", original)
    pieza.setText(tr(original))


def texto(contenido, nombre="", traducir=True):
    etiqueta = QLabel(contenido)
    if traducir and contenido in i18n.ES:
        poner(etiqueta, contenido)
    etiqueta.setObjectName(nombre)
    etiqueta.setTextFormat(Qt.PlainText)  # device names are not HTML
    if nombre in ("verde", "gris"):
        etiqueta.setFixedHeight(28)
    return etiqueta


def imagen(mapa):
    etiqueta = QLabel()
    etiqueta.setPixmap(mapa)
    return etiqueta


def boton(contenido, nombre_icono, accion=None, clase="", color=None):
    b = QPushButton(contenido)
    if contenido in i18n.ES:
        poner(b, contenido)
    b.setObjectName(clase)
    b.setIcon(icono(nombre_icono, color) if color else icono(nombre_icono))
    b.setCursor(Qt.PointingHandCursor)
    if accion:
        b.clicked.connect(lambda _=False: accion())
    return b


def marcar(etiqueta, contenido, bien):
    """Changes the text and color of a status pill."""
    etiqueta.setProperty("es", None)
    etiqueta.setText(contenido)
    etiqueta.setObjectName("verde" if bien else "gris")
    etiqueta.style().polish(etiqueta)


class Fondo(QObject):
    """Runs slow tasks in another thread and returns the result on the window's thread."""
    listo = Signal(object, object, object)

    def __init__(self):
        super().__init__()
        self.listo.connect(lambda funcion, valor, error: funcion(valor, error))

    def __call__(self, tarea, al_terminar):
        def trabajar():
            try:
                self.listo.emit(al_terminar, tarea(), None)
            except Exception as error:  # the window must hear about any failure
                self.listo.emit(al_terminar, None, error)

        threading.Thread(target=trabajar, daemon=True).start()


def resaltar(pieza, estilo):
    """Changes a button's look ("aviso" is yellow) and repaints it."""
    pieza.setObjectName(estilo)
    pieza.style().unpolish(pieza)
    pieza.style().polish(pieza)


class VentanaQR(QDialog):
    """The QR and, when a request arrives, the approve or reject buttons."""

    def __init__(self, padre, servidores, fondo):
        super().__init__(padre)
        self.panel, self.movil = servidores
        self.fondo, self.url, self.solicitud = fondo, "", None
        self.setWindowTitle(tr('Pair new device'))
        self.setMinimumWidth(420)
        orden = QVBoxLayout(self)
        self.titulo, self.qr, self.detalle = texto("", "seccion"), QLabel(), texto("", "suave")
        self.copiar = boton('Copy link', "copiar", self.copiar_enlace)
        # Restartable timer: copying again simply starts the 3 seconds over.
        self.volver = QTimer(self, singleShot=True, interval=3000, timeout=self.restaurar_copiar)
        self.aprobar = boton('Approve', "mas", lambda: self.resolver(True))
        self.rechazar = boton('Reject', "cerrar", lambda: self.resolver(False), "peligro", ROJO)
        aviso = texto('⚠ The other device must be connected to Tailscale.', "alerta")
        aviso.setWordWrap(True)
        aviso.setAlignment(Qt.AlignCenter)
        orden.addWidget(aviso)
        for pieza in (self.titulo, self.qr, self.detalle, self.copiar, self.aprobar, self.rechazar):
            if isinstance(pieza, QLabel):
                pieza.setAlignment(Qt.AlignCenter)
                pieza.setWordWrap(True)
            orden.addWidget(pieza)
        self.panel.abierto = True
        self.reloj = QTimer(self, timeout=self.pintar)
        self.reloj.start(1000)
        self.finished.connect(self.cerrar)
        self.pintar()

    def copiar_enlace(self):
        QApplication.clipboard().setText(self.url)
        poner(self.copiar, 'Copied to clipboard')
        resaltar(self.copiar, "copiado")
        self.volver.start()

    def restaurar_copiar(self):
        poner(self.copiar, 'Copy link')
        resaltar(self.copiar, "")

    def pintar(self):
        s = self.panel.buzon.ver()
        pendiente = bool(s and s.estado == "pendiente")
        self.solicitud = s if pendiente else None
        for b in (self.aprobar, self.rechazar):
            b.setVisible(pendiente)
        self.qr.setVisible(not pendiente)
        self.copiar.setVisible(not pendiente)
        if pendiente:
            self.titulo.setText(tr('Pair this device?'))
            self.detalle.setText(f"{s.nombre} · {tr(TIPOS.get(s.tipo, 'Device'))} · {s.ip}\n"
                                 + tr('It will be able to control this PC. Approve only if you just sent the PIN.'))
            return
        url = self.panel.url()
        if url != self.url:
            self.url, datos = url, io.BytesIO()
            segno.make(url).save(datos, kind="png", scale=7, border=3, light="white")
            mapa = QPixmap()
            mapa.loadFromData(datos.getvalue())
            self.qr.setPixmap(mapa)
        self.titulo.setText(tr('Scan or share the link'))
        ultimo = {"ok": 'Paired. Go back to Moonlight.', "fallo": 'Pairing failed.',
                  "enviando": 'Pairing…'}.get(s.estado if s else "", "")
        self.detalle.setText(f"{tr(ultimo)}\n{url}".strip())

    def resolver(self, aprobar):
        if self.solicitud:
            ident = self.solicitud.id
            self.fondo(lambda: self.panel.resolver(ident, aprobar), lambda *_: None)

    def cerrar(self):
        self.reloj.stop()
        self.panel.abierto = False
        if time.monotonic() >= self.panel.hasta:
            self.panel.buzon.cancelar()
        self.parent().qr = None
        self.parent().ajustar_servidor()


class VentanaConfianza(QDialog):
    """Trusted devices: list, revoke and add. Adding is only possible here, on the PC."""

    def __init__(self, padre):
        super().__init__(padre)
        self.setWindowTitle(tr('Trusted devices'))
        self.setMinimumWidth(420)
        orden = QVBoxLayout(self)
        self.lista, self.detalle, self.qr, self.url = QVBoxLayout(), texto("", "suave"), QLabel(), ""
        self.detalle.setWordWrap(True)
        orden.addLayout(self.lista)
        for pieza in (self.qr, self.detalle):
            pieza.setAlignment(Qt.AlignCenter)
            orden.addWidget(pieza)
        self.anadir = boton('Add trusted device', "mas", self.empezar)
        self.aprobar = boton('Approve', "mas", lambda: self.resolver(True))
        self.rechazar = boton('Reject', "cerrar", lambda: self.resolver(False), "peligro", ROJO)
        for b in (self.anadir, self.aprobar, self.rechazar):
            orden.addWidget(b)
        self.reloj = QTimer(self, timeout=self.pintar)
        self.reloj.start(1000)
        self.finished.connect(self.cerrar)
        self.vistos = None
        self.pintar()

    def empezar(self):
        ventana = self.parent()
        if not ventana.guardada:
            return ventana.avisar('First save your Sunshine session with "Remember me".')

        def abrir(error):
            if error:
                return ventana.avisar(str(error))
            ventana.servidores[0].alta = Alta()

        ventana.con_servidor(abrir)

    def pintar(self):
        ventana = self.parent()
        vistos = ventana.confianza.lista()
        if [d["id"] for d in vistos] != self.vistos:
            self.vistos = [d["id"] for d in vistos]
            while self.lista.count():
                self.lista.takeAt(0).widget().deleteLater()
            for d in vistos:
                self.lista.addWidget(boton(f"{tr('Revoke')}: {d['nombre']} ({d['ip']})", "papelera",
                                           lambda d=d: self.revocar(d["id"]), "peligro", ROJO))
        servidores = ventana.servidores
        a = servidores[0].alta if servidores else None
        vivo = bool(a and a.vigente() and a.estado in ("esperando", "pendiente"))
        pendiente = vivo and a.estado == "pendiente"
        self.anadir.setVisible(not vivo)
        self.aprobar.setVisible(pendiente)
        self.rechazar.setVisible(pendiente)
        self.qr.setVisible(vivo and not pendiente)
        if pendiente:
            self.detalle.setText(f"{a.datos['nombre']} · {a.datos['ip']}\n{tr('Code')}: {a.datos['codigo']}\n"
                                 + tr('Approve only if the device shows the same code. It will be able to let others in.'))
        elif vivo:
            url = servidores[0].url().rsplit("/p/", 1)[0] + "/alta/" + a.token
            if url != self.url:
                self.url, datos, mapa = url, io.BytesIO(), QPixmap()
                segno.make(url).save(datos, kind="png", scale=7, border=3, light="white")
                mapa.loadFromData(datos.getvalue())
                self.qr.setPixmap(mapa)
            self.detalle.setText(tr('Scan with the device you trust') + f"\n{url}")
        else:
            self.detalle.setText(tr('They can switch on the QR and approve access, like this PC.'))

    def resolver(self, aceptar):
        try:
            self.parent().servidores[0].alta.resolver(aceptar, self.parent().confianza)
        except OSError as error:
            self.parent().avisar(str(error))
        self.pintar()

    def revocar(self, ident):
        try:
            self.parent().confianza.revocar(ident)
        except OSError as error:
            self.parent().avisar(str(error))
        self.pintar()

    def cerrar(self):
        self.reloj.stop()
        ventana = self.parent()
        if ventana.servidores:
            ventana.servidores[0].alta = None
        ventana.ventana_confianza = None
        ventana.ajustar_servidor()


class Servicio:
    """Tailscale or Sunshine card."""

    def __init__(self, ventana, programa):
        self.ventana, self.programa, self.estado = ventana, programa, None
        self.marco, fila = caja(QHBoxLayout, "tarjeta", 18, 14)
        ficha, dentro = caja(nombre="ficha", margen=10)
        dentro.addWidget(imagen(QPixmap(str(RECURSOS / f"icon_{programa}.png"))))
        fila.addWidget(ficha)
        columna = QVBoxLayout()
        arriba = QHBoxLayout()
        arriba.addWidget(texto(programa.title(), "seccion"))
        self.pastilla = texto('Checking…', "gris")
        arriba.addWidget(self.pastilla)
        arriba.addStretch()
        columna.addLayout(arriba)
        self.detalle = texto("", "suave")
        columna.addWidget(self.detalle)
        fila.addLayout(columna, 1)
        self.boton = boton('Settings', "engranaje", self.pulsar)
        fila.addWidget(self.boton)

    def pintar(self, estado, detalle):
        self.estado = estado
        explicacion, etiqueta = guide.PASOS.get((self.programa, estado), (None, None))
        marcar(self.pastilla, "● " + tr(NOMBRE_LISTO[self.programa]) if estado == "listo"
               else tr(explicacion or 'Unknown'), estado == "listo")
        self.detalle.setText(tr(detalle))
        falta = estado == "falta"
        poner(self.boton, "⚠ Install" if falta else etiqueta or 'Settings')
        resaltar(self.boton, "aviso" if falta else "")
        self.boton.setEnabled(not self.ventana.ocupado)

    def pulsar(self):
        if self.estado == "listo" and self.programa == "sunshine":
            self.ventana.abrir_sunshine()
        elif self.estado == "listo":
            webbrowser.open("https://login.tailscale.com/admin/machines"
                            if self.programa == "tailscale" else config.SUNSHINE_URL)
        elif self.estado:
            self.ventana.reparar(self.programa, self.estado)


class Ventana(QMainWindow):
    def __init__(self):
        super().__init__()
        self.fondo, self.qr, self.ocupado, self.hay_nueva = Fondo(), None, False, False
        self.estados, self.revisando, self.dibujada = {}, False, None
        self.confianza, self.servidores, self.ventana_confianza = Confianza(), None, None
        self.arrancando = False
        QTimer(self, timeout=self.ajustar_servidor, interval=10000).start()  # Tailscale may come up late
        self.setWindowTitle(f"TwilightPair {config.VERSION}")
        self.setWindowIcon(QIcon(str(RECURSOS / "logo.png")))
        raiz, orden = caja(nombre="fondo", hueco=0)
        self.setCentralWidget(raiz)

        # Header: title and status on the left, logo in the middle.
        cabecera, fila = caja(QHBoxLayout, "cabecera", 16)
        izquierda = QHBoxLayout()
        izquierda.addWidget(texto('Control Panel', "titulo"))
        self.general = texto('Checking…', "gris")
        izquierda.addWidget(self.general)
        izquierda.addStretch()
        fila.addLayout(izquierda, 1)
        fila.addWidget(imagen(QPixmap(str(RECURSOS / "logo.png")).scaledToHeight(
            56, Qt.SmoothTransformation)))
        fila.addStretch(1)
        self.app_nueva = None
        self.boton_app = boton("", "actualizar", self.pulsar_app)
        self.estado_app = 'Checking…'
        fila.addWidget(self.boton_app)
        fila.addWidget(boton("Advanced settings", "engranaje", self.abrir_avanzado))
        # Button with a menu, so it looks as rounded as the rest.
        self.selector = QPushButton(f"{i18n.LANGUAGES[i18n.current]}  ▾")
        self.selector.setCursor(Qt.PointingHandCursor)
        menu = QMenu(self.selector)
        menu.setWindowFlags(menu.windowFlags() | Qt.FramelessWindowHint | Qt.NoDropShadowWindowHint)
        menu.setAttribute(Qt.WA_TranslucentBackground)  # no white corners
        for codigo, nombre_idioma in i18n.LANGUAGES.items():
            menu.addAction(nombre_idioma, lambda c=codigo: self.cambiar_idioma(c))
        self.selector.clicked.connect(lambda _=False: menu.popup(self.selector.mapToGlobal(
            self.selector.rect().bottomLeft())))
        fila.addWidget(self.selector)
        orden.addWidget(cabecera)

        cuerpo, vertical = caja(margen=24, hueco=18)
        orden.addWidget(cuerpo, 1)
        vertical.addWidget(texto('Services', "seccion"))
        arriba = QHBoxLayout()
        arriba.setSpacing(24)
        self.servicios = {p: Servicio(self, p) for p in ("tailscale", "sunshine")}
        for s in self.servicios.values():
            arriba.addWidget(s.marco, 1)
        vertical.addLayout(arriba)
        abajo = QHBoxLayout()
        abajo.setSpacing(24)
        abajo.addWidget(self.credenciales(), 1)
        abajo.addWidget(self.emparejados(), 1)
        vertical.addLayout(abajo, 1)

        QTimer(self, timeout=self.revisar).start(4000)
        self.revisar()
        self.buscar_actualizacion()
        self.comprobar_app()
        self.comprobar_sistema()
        reloj = QTimer(self)  # setup happens in another window: look again
        reloj.timeout.connect(self.comprobar_sistema)
        reloj.start(15000)
        self.almacen, self.guardada = None, None
        self.fondo(self.leer_sesion, self.poner_sesion)
        raiz.setFocusPolicy(Qt.ClickFocus)
        raiz.setFocus()

    # Updates of the app itself.
    def comprobar_sistema(self):
        self.fondo(system_check.configurado, self.pintar_sistema)

    def pintar_sistema(self, listo, error):
        if error:
            return  # no reliable answer: leave the button as it was
        poner(self.boton_config, f"{config.SISTEMA} configured" if listo
              else f"⚠ Set up {config.SISTEMA}")
        self.boton_config.setObjectName("hecho" if listo else "aviso")
        self.boton_config.style().unpolish(self.boton_config)
        self.boton_config.style().polish(self.boton_config)

    def pintar_app(self):
        self.boton_app.setText(f"{tr('Update TwilightPair')} v{self.app_nueva['version']}"
                               if self.app_nueva else f"v{config.VERSION} · {tr(self.estado_app)}")

        resaltar(self.boton_app, "aviso" if self.app_nueva else "")

    def abrir_avanzado(self):
        AdvancedDialog(self).exec()

    def comprobar_app(self):
        if app_updater.gestionada():  # no network request and nothing to click
            self.estado_app = 'Updated by your package manager'
            self.boton_app.setEnabled(False)
            return self.pintar_app()
        self.estado_app = 'Checking…'
        self.pintar_app()
        self.fondo(app_updater.buscar, self.avisar_app)

    def avisar_app(self, nueva, error):
        self.app_nueva = nueva
        self.estado_app = 'Could not check' if error else 'Up to date'
        self.pintar_app()

    def abrir_sunshine(self):
        """Signed in automatically if there is a saved session; otherwise the usual browser."""
        if not self.guardada:
            return webbrowser.open(config.SUNSHINE_URL)
        proceso = getattr(self, "proceso_sunshine", None)
        if proceso and proceso.poll() is None:
            return  # already open
        empaquetada = app_updater.empaquetada()
        orden = [sys.executable] + (["--sunshine"] if empaquetada else ["-m", "twilightpair.sunshine_window"])
        raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        try:
            proceso = subprocess.Popen(orden, cwd=None if empaquetada else raiz,
                                       env=dict(os.environ, PYINSTALLER_RESET_ENVIRONMENT="1"))
        except OSError:
            return webbrowser.open(config.SUNSHINE_URL)
        self.proceso_sunshine = proceso

        def vigilar(codigo, _):
            if codigo not in (0, None):  # the window failed here: use the browser
                webbrowser.open(config.SUNSHINE_URL)

        self.fondo(proceso.wait, vigilar)

    def pulsar_app(self):
        if self.app_nueva:
            self.actualizar_app()
        else:
            self.comprobar_app()

    # Saved session. The keyring may ask to be unlocked, so it runs in another thread.
    def leer_sesion(self):
        almacen = keystore.abrir()
        return almacen, keystore.leer(almacen) if almacen else None

    def poner_sesion(self, valor, error):
        self.almacen, datos = valor or (None, None)
        self.recordar.setEnabled(bool(self.almacen))
        self.olvidar.setEnabled(bool(self.almacen))
        self.sin_llavero.setVisible(not self.almacen)
        if datos and not (self.usuario.text() or self.clave.text()):
            self.guardada = datos
            self.dar_credenciales()
            self.ajustar_servidor()
            self.usuario.setText(datos[0])
            self.clave.setText(datos[1])
            self.recordar.setChecked(True)
            self.cargar_dispositivos()

    def pulsar_recordar(self, marcada):
        if marcada:
            self.cargar_dispositivos()  # only saved if Sunshine accepts the credentials
        else:
            self.borrar_sesion()

    def borrar_sesion(self):
        self.guardada = None
        self.dar_credenciales()
        self.ajustar_servidor()
        if self.almacen:
            self.fondo(lambda: keystore.olvidar(self.almacen),
                       lambda _, error: error and self.avisar(str(error)))

    def olvidar_sesion(self):
        self.recordar.setChecked(False)
        self.borrar_sesion()
        self.usuario.clear()
        self.clave.clear()
        self.dibujada = None
        self.cuenta.setText("")
        self.vaciar(tr('Enter your username and password to see them.'))

    def guardar_sesion(self, credenciales):
        if self.almacen and self.recordar.isChecked() and credenciales != self.guardada:
            self.guardada = credenciales
            self.dar_credenciales()
            self.ajustar_servidor()

            def terminar(_, error):
                if error:
                    self.guardada = None
                    self.recordar.setChecked(False)
                    self.avisar(str(error))

            self.fondo(lambda: keystore.guardar(self.almacen, *credenciales), terminar)

    def actualizar_app(self):
        if not app_updater.empaquetada():  # running from source there is nothing to replace
            return webbrowser.open(app_updater.PAGINA)
        if self.ocupado or self.qr or QMessageBox.question(
                self, "TwilightPair", f"v{self.app_nueva['version']}: " + tr(
                    'TwilightPair will download the update and restart. Continue?')) != QMessageBox.Yes:
            return
        self.ocupado = True
        self.boton_app.setEnabled(False)
        self.boton_app.setText(tr('Downloading…'))

        def terminar(_, error):
            if not error:
                return QApplication.quit()
            self.ocupado = False
            self.boton_app.setEnabled(True)
            self.pintar_app()
            self.avisar(f"{tr('TwilightPair could not be updated.')}\n{error}")

        self.fondo(lambda: app_updater.instalar(self.app_nueva), terminar)

    def cambiar_idioma(self, codigo):
        i18n.set_language(codigo)
        self.selector.setText(f"{i18n.LANGUAGES[codigo]}  ▾")
        for pieza in (self.findChildren(QLabel) + self.findChildren(QPushButton)
                      + self.findChildren(QCheckBox)):
            if pieza.property("es"):
                pieza.setText(tr(pieza.property("es")))
        self.pintar_app()
        self.dibujada = None  # forces the list to be redrawn in the new language
        self.revisar()

    def credenciales(self):
        marco, orden = caja(nombre="tarjeta", margen=22)
        orden.addWidget(texto('Sunshine credentials', "seccion"))
        campos = []
        for titulo, nombre, extra in (('Sunshine username', "usuario", "copiar"),
                                      ('Password', "candado", "ojo")):
            orden.addWidget(texto(titulo))
            campo, fila = caja(QHBoxLayout, "campo")
            fila.setContentsMargins(12, 0, 8, 0)
            fila.addWidget(imagen(dibujo(nombre, SUAVE)))
            entrada = QLineEdit()
            entrada.editingFinished.connect(self.cargar_dispositivos)
            fila.addWidget(entrada, 1)
            b = boton("", extra, clase="plano")
            b.setToolTip(tr('Copy username' if extra == "copiar" else 'Show or hide'))
            fila.addWidget(b)
            orden.addWidget(campo)
            campos.append((entrada, b))
        (self.usuario, copiar), (self.clave, ver) = campos
        self.clave.setEchoMode(QLineEdit.Password)
        copiar.clicked.connect(lambda: QApplication.clipboard().setText(self.usuario.text()))
        ver.clicked.connect(lambda: self.clave.setEchoMode(
            QLineEdit.Normal if self.clave.echoMode() == QLineEdit.Password else QLineEdit.Password))
        sesion = QHBoxLayout()
        self.recordar = QCheckBox()
        llave = QLabel()
        llave.setPixmap(QPixmap(str(RECURSOS / "key.png")).scaled(
            18, 18, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        sesion.addWidget(llave)
        sesion.addWidget(texto('Remember me'))
        self.recordar.clicked.connect(self.pulsar_recordar)  # "clicked": only when the user presses it
        self.olvidar = boton('Forget session', "papelera", self.olvidar_sesion, "peligro", ROJO)
        self.recordar.setEnabled(False)
        self.olvidar.setEnabled(False)
        sesion.addWidget(self.recordar)
        sesion.addStretch()
        sesion.addWidget(self.olvidar)
        orden.addLayout(sesion)
        self.sin_llavero = texto('No system keyring is available to save the session.', "suave")
        self.sin_llavero.setWordWrap(True)
        self.sin_llavero.hide()
        orden.addWidget(self.sin_llavero)
        fila = QHBoxLayout()
        self.boton_config = boton(f"Set up {config.SISTEMA}",
                                  "linux" if config.LINUX else "windows", self.configurar)
        fila.addWidget(self.boton_config, 1)
        self.actualizar = boton('Sunshine: up to date', "actualizar", self.pulsar_actualizar)
        fila.addWidget(self.actualizar, 1)
        orden.addSpacing(8)
        orden.addLayout(fila)
        orden.addStretch()
        return marco

    def emparejados(self):
        marco, orden = caja(nombre="tarjeta", margen=22)
        titulo = QHBoxLayout()
        titulo.addWidget(imagen(dibujo("dispositivo")))
        titulo.addWidget(texto('Paired devices', "seccion"), 1)
        self.cuenta = texto("", "seccion")
        titulo.addWidget(self.cuenta)
        orden.addLayout(titulo)
        zona = QScrollArea()
        zona.setWidgetResizable(True)
        lista, self.lista = caja(nombre="lista")
        zona.setWidget(lista)
        zona.viewport().setAutoFillBackground(False)
        lista.setAutoFillBackground(False)
        orden.addWidget(zona, 1)
        fila = QHBoxLayout()
        self.nuevo = boton('Pair new device', "mas", self.emparejar)
        fila.addWidget(self.nuevo, 1)
        fila.addWidget(boton('Trusted devices', "candado", self.abrir_confianza))
        self.boton_cancelar = boton('Cancel request', "cerrar", self.cancelar)
        self.iconos_cancelar = (self.boton_cancelar.icon(), boton("", "cerrar", color=ROJO).icon())
        self.en_sunshine = False  # Sunshine is waiting for a PIN
        QTimer(self, timeout=self.pintar_cancelar).start(1000)
        self.invitados = Guests(self)
        fila.addWidget(boton('Guests', "candado", self.invitados.open))
        fila.addWidget(self.boton_cancelar)
        orden.addLayout(fila)
        self.vaciar('Enter your username and password to see them.')
        return marco

    def sunshine(self):
        return Sunshine(config.SUNSHINE_URL, self.usuario.text(), self.clave.text())

    def avisar(self, mensaje):
        QMessageBox.warning(self, "TwilightPair", tr(mensaje))

    # Service status and device list.
    def pintar_cancelar(self):
        s = self.servidores[0].buzon.ver() if self.servidores else None
        rojo = self.en_sunshine or bool(s and s.estado == "pendiente")
        if rojo != (self.boton_cancelar.objectName() == "peligro"):
            resaltar(self.boton_cancelar, "peligro" if rojo else "")
            self.boton_cancelar.setIcon(self.iconos_cancelar[rojo])

    def revisar(self):
        if self.revisando:
            return
        self.revisando = True

        def mirar():
            estados = guide.revisar()
            try:
                ip = tailscale.obtener_datos()[1]
            except tailscale.ErrorTailscale:
                ip = ""
            try:
                self.en_sunshine = bool(self.guardada and Sunshine(
                    config.SUNSHINE_URL, *self.guardada).pendientes())
            except ErrorSunshine:
                self.en_sunshine = False
            return estados, ip

        def pintar(valor, error):
            self.revisando = False
            self.estados, ip = valor or ({}, "")
            detalles = {"tailscale": ip, "sunshine": 'Streaming server active'
                        if self.estados.get("sunshine") == "listo" else ""}
            for programa, servicio in self.servicios.items():
                servicio.pintar(self.estados.get(programa), detalles[programa])
            listo = set(self.estados.values()) == {"listo"}
            marcar(self.general, tr('Online / Ready' if listo else 'Setup needed'), listo)
            self.cargar_dispositivos()

        self.fondo(mirar, pintar)

    def cargar_dispositivos(self):
        if not (self.usuario.text() and self.clave.text()):
            return
        credenciales = (self.usuario.text(), self.clave.text())
        # A password that already failed is not retried by itself.
        if credenciales == getattr(self, "rechazadas", None):
            return
        sunshine = self.sunshine()

        def pedir():
            clientes = sunshine.clientes()
            try:
                return clientes, tailscale.en_linea()
            except tailscale.ErrorTailscale:
                return clientes, set()

        def pintar(valor, error):
            if error:
                if getattr(error, "codigo", None) == 401:
                    self.rechazadas = credenciales
                    if credenciales == self.guardada:  # no longer valid: forget it
                        self.borrar_sesion()
                        self.clave.clear()
                self.cuenta.setText("")
                return self.vaciar(str(error))
            self.guardar_sesion(credenciales)
            self.pintar_dispositivos(*valor)

        self.fondo(pedir, pintar)

    def vaciar(self, mensaje=""):
        self.dibujada = None
        while self.lista.count():
            hijo = self.lista.takeAt(0).widget()
            if hijo:
                hijo.deleteLater()
        if mensaje:
            aviso = texto(mensaje, "suave")
            aviso.setWordWrap(True)
            self.lista.addWidget(aviso)
            self.lista.addStretch()

    def pintar_dispositivos(self, clientes, conectados):
        huella = [(c.get("uuid"), c.get("name"), partes(c.get("name"))[1] in conectados)
                  for c in clientes]
        if huella == self.dibujada:
            return  # nothing changed: this keeps the list from jumping while scrolling
        self.cuenta.setText(f"({len(clientes)})")
        self.vaciar("" if clientes else 'None yet.')
        self.dibujada = huella
        for cliente in clientes:
            nombre, ip, tipo = partes(cliente.get("name"))
            marco, fila = caja(QHBoxLayout, "fila", 14, 14)
            fila.addWidget(imagen(dibujo(tipo or "dispositivo", tam=28)))
            columna = QVBoxLayout()
            columna.addWidget(texto(nombre, traducir=False))
            columna.addWidget(texto(" • ".join(filter(None, (tr(TIPOS.get(tipo, 'Device')), ip))),
                                    "suave"))
            fila.addLayout(columna, 1)
            activo = ip in conectados
            fila.addWidget(texto('Connected' if activo else 'Paired',
                                 "verde" if activo else "gris"))
            fila.addWidget(boton('Unpair', "papelera",
                                 lambda c=cliente, n=nombre: self.desemparejar(c, n), "peligro", ROJO))
            self.lista.addWidget(marco)
        if clientes:
            self.lista.addStretch()

    def desemparejar(self, cliente, nombre):
        if QMessageBox.question(self, "TwilightPair", f"{tr('Unpair')} {nombre}?") != QMessageBox.Yes:
            return
        sunshine = self.sunshine()

        def terminar(_, error):
            if error:
                self.avisar(str(error))
            self.cargar_dispositivos()

        self.fondo(lambda: sunshine.desemparejar(cliente["uuid"]), terminar)

    # Pair and cancel.
    def con_servidor(self, al_terminar):
        """One server, shared by the QR window and the trusted devices."""
        if self.arrancando:
            return QTimer.singleShot(200, lambda: self.con_servidor(al_terminar))
        if self.servidores:
            self.dar_credenciales()
            return al_terminar(None)
        self.arrancando = True

        def preparar():
            nombre, ip = tailscale.obtener_datos()
            nuevos = crear_servidores(Sesion(config.CADUCIDAD_SEGUNDOS), None, nombre, ip,
                                      config.PUERTO, self.confianza)
            nuevos[0].abierto = False
            threading.Thread(target=nuevos[1].serve_forever, daemon=True).start()
            return nuevos

        def terminar(servidores, error):
            self.arrancando = False
            if isinstance(error, OSError) and (error.errno == errno.EADDRINUSE
                                               or getattr(error, "winerror", 0) == 10048):
                error = OSError(tr('Port 8765 is busy. Close other copies of TwilightPair.'))
            if not error:
                self.servidores = servidores
                self.dar_credenciales()
            al_terminar(error)

        self.fondo(preparar, terminar)

    def dar_credenciales(self):
        if self.servidores and self.guardada:
            self.servidores[0].sunshine = Sunshine(config.SUNSHINE_URL, *self.guardada)
        elif self.servidores and not self.qr:
            self.servidores[0].sunshine = None  # session forgotten

    def ajustar_servidor(self):
        if self.qr or self.ventana_confianza or (self.guardada and self.confianza.lista()):
            return self.con_servidor(lambda error: error and print(error))
        servidores, self.servidores = self.servidores, None
        if servidores:
            def apagar():
                servidores[1].shutdown()
                for s in servidores:
                    s.server_close()
            threading.Thread(target=apagar, daemon=True).start()

    def abrir_confianza(self):
        if not self.ventana_confianza:
            self.ventana_confianza = VentanaConfianza(self)
        self.ventana_confianza.show()
        self.ventana_confianza.raise_()

    def emparejar(self):
        if self.qr:
            return self.qr.raise_()
        if set(self.estados.values()) != {"listo"}:
            return self.avisar('Tailscale and Sunshine must be ready first.')
        sunshine = self.sunshine()
        self.rechazadas = None
        self.nuevo.setEnabled(False)

        def abrir(error):
            self.nuevo.setEnabled(True)
            if error:
                return self.avisar(str(error))
            self.servidores[0].sunshine = sunshine  # just checked
            self.qr = VentanaQR(self, self.servidores, self.fondo)
            self.qr.show()

        def comprobado(_, error):
            if error:
                return abrir(error)
            self.con_servidor(abrir)

        self.fondo(sunshine.pendientes, comprobado)  # checks the credentials

    def cancelar(self):
        sunshine = self.sunshine()
        if self.qr:
            self.qr.panel.buzon.cancelar()

        def terminar(cuantas, error):
            if error:
                return self.avisar(f"{error}\n{tr('Check username and password.')}")
            QMessageBox.information(self, "TwilightPair", tr('Request cancelled.' if cuantas
                                    else 'Sunshine had no pending requests.'))

        self.fondo(sunshine.cancelar_pendientes, terminar)

    # Install, set up and update.
    def configurar(self):
        if config.LINUX:
            return self.fondo(lambda: linux.configurar(config.PUERTO),
                              lambda ok, _: ok or self.avisar('Setup could not be completed.'))
        if not elevation.lanzar(config.PUERTO):
            self.avisar('Windows did not grant permission.')

    def reparar(self, programa, estado):
        try:
            if estado == "falta":
                self.instalar(programa)
            elif config.LINUX and programa == "tailscale":
                self.fondo(linux.iniciar_sesion, lambda *_: None)
            elif estado == "sin_sesion":
                subprocess.Popen([tailscale._buscar_ejecutable(), "login"], creationflags=CONSOLA)
            elif estado == "sin_usuario":
                webbrowser.open("https://localhost:47990")
            elif programa == "tailscale":
                carpeta = os.path.dirname(tailscale._buscar_ejecutable())
                subprocess.Popen([os.path.join(carpeta, "tailscale-ipn.exe")])
            else:
                self.configurar()
        except (OSError, tailscale.ErrorTailscale) as error:
            self.avisar(str(error))

    def instalar(self, programa):
        if self.ocupado:
            return
        self.ocupado = True

        def terminar(ok, _):
            self.ocupado = False
            if not ok:
                self.avisar('Installation failed. Check the terminal messages.')

        ejecutar = lambda orden: subprocess.run(orden, creationflags=CONSOLA)
        self.fondo((lambda: linux.instalar(programa)) if config.LINUX
                   else lambda: installer.instalar(programa, ejecutar), terminar)

    def buscar_actualizacion(self):
        poner(self.actualizar, 'Sunshine: checking…')
        self.actualizar.setEnabled(False)

        def pintar(hay, error):
            resaltar(self.actualizar, "aviso" if hay else "")
            self.hay_nueva = bool(hay)
            poner(self.actualizar, 'Update Sunshine' if hay else
                                    'Sunshine: could not check' if error or hay is None
                                    else 'Sunshine: up to date')
            self.actualizar.setEnabled(True)

        self.fondo(linux.hay_actualizacion if config.LINUX
                   else sunshine_updates.hay_actualizacion, pintar)

    def pulsar_actualizar(self):
        if not self.hay_nueva:
            return self.buscar_actualizacion()
        aviso = tr('Updating will interrupt the current stream. Continue?')
        if config.LINUX and shutil.which("pacman"):
            aviso += "\n" + tr('On Arch the whole system will be updated.')
        if self.ocupado or QMessageBox.question(self, "TwilightPair", aviso) != QMessageBox.Yes:
            return
        self.ocupado = True
        poner(self.actualizar, 'Updating…')
        self.actualizar.setEnabled(False)

        def terminar(ok, _):
            self.ocupado = False
            if not ok:
                self.avisar('Sunshine could not be updated.')
            self.buscar_actualizacion()

        ejecutar = lambda orden: subprocess.run(orden, creationflags=CONSOLA)
        self.fondo(linux.actualizar if config.LINUX
                   else lambda: sunshine_updates.actualizar(ejecutar), terminar)


def ya_abierta(nombre):
    """True if another copy is running; it is asked to show its window."""
    enchufe = QLocalSocket()
    enchufe.connectToServer(nombre)
    return enchufe.waitForConnected(500)


def main():
    # An .exe without a console has nowhere to write: without this, print() would fail.
    if sys.stdout is None:
        sys.stdout = sys.stderr = open(os.devnull, "w", encoding="utf-8")
    if "--sunshine" in sys.argv:
        from . import sunshine_window  # loads the browser engine only in this process
        return sunshine_window.main()
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    # Dark palette: popup windows do not always obey the style sheet.
    app.setPalette(QPalette(QColor("#2d3038"), QColor("#22252b")))
    nombre = f"twilightpair-{getpass.getuser()}"
    # After an update the old copy is still closing: do not give way to it.
    if not os.environ.pop("TWILIGHTPAIR_RESTARTED", "") and ya_abierta(nombre):
        return
    QLocalServer.removeServer(nombre)  # leftover from a crash
    unica = QLocalServer()
    unica.setSocketOptions(QLocalServer.UserAccessOption)
    unica.listen(nombre)
    app_updater.limpiar()
    app.setStyleSheet(HOJA)
    app.setDesktopFileName("twilightpair")
    ventana = Ventana()
    ventana.resize(1180, 720)
    ventana.show()

    def mostrar():
        unica.nextPendingConnection()
        ventana.showNormal()
        ventana.raise_()
        ventana.activateWindow()

    unica.newConnection.connect(mostrar)
    sys.exit(app.exec())
