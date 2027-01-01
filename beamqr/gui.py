"""La ventana "Panel de Control" (Qt), igual en Windows y Linux."""
import io
import os
import shutil
import subprocess
import sys
import threading
import webbrowser

import segno
from PySide6.QtCore import QObject, QTimer, Qt, Signal
from PySide6.QtGui import QColor, QIcon, QPalette, QPixmap
from PySide6.QtWidgets import (QApplication, QCheckBox, QDialog, QFrame, QHBoxLayout, QLabel, QMenu, QLineEdit,
                               QMainWindow, QMessageBox, QPushButton, QScrollArea, QVBoxLayout,
                               QWidget)

from . import actualizaciones, actualizador, config, configurar, guia, idiomas, instalador, linux, llavero, sistema_listo, tailscale
from .dispositivos import TIPOS, partes
from .idiomas import tr
from .estilo import HOJA, RECURSOS, ROJO, SUAVE, dibujo, icono
from .server import crear_servidores
from .session import Sesion
from .sunshine import ErrorSunshine, Sunshine

CONSOLA = getattr(subprocess, "CREATE_NEW_CONSOLE", 0)
NOMBRE_LISTO = {"tailscale": "Conectado (Listo)", "sunshine": "En ejecución (Listo)"}


def caja(tipo=QVBoxLayout, nombre="", margen=0, hueco=10):
    marco = QFrame()
    marco.setObjectName(nombre)
    orden = tipo(marco)
    orden.setContentsMargins(margen, margen, margen, margen)
    orden.setSpacing(hueco)
    return marco, orden


def poner(pieza, original):
    """Escribe el texto traducido y recuerda el original para poder cambiar de idioma."""
    pieza.setProperty("es", original)
    pieza.setText(tr(original))


def texto(contenido, nombre="", traducir=True):
    etiqueta = QLabel(contenido)
    if traducir and contenido in idiomas.EN:
        poner(etiqueta, contenido)
    etiqueta.setObjectName(nombre)
    etiqueta.setTextFormat(Qt.PlainText)  # los nombres de dispositivos no son HTML
    if nombre in ("verde", "gris"):
        etiqueta.setFixedHeight(28)
    return etiqueta


def imagen(mapa):
    etiqueta = QLabel()
    etiqueta.setPixmap(mapa)
    return etiqueta


def boton(contenido, nombre_icono, accion=None, clase="", color=None):
    b = QPushButton(contenido)
    if contenido in idiomas.EN:
        poner(b, contenido)
    b.setObjectName(clase)
    b.setIcon(icono(nombre_icono, color) if color else icono(nombre_icono))
    b.setCursor(Qt.PointingHandCursor)
    if accion:
        b.clicked.connect(lambda _=False: accion())
    return b


def marcar(etiqueta, contenido, bien):
    """Cambia el texto y el color de una pastilla de estado."""
    etiqueta.setProperty("es", None)
    etiqueta.setText(contenido)
    etiqueta.setObjectName("verde" if bien else "gris")
    etiqueta.style().polish(etiqueta)


class Fondo(QObject):
    """Ejecuta tareas lentas en otro hilo y devuelve el resultado en el de la ventana."""
    listo = Signal(object, object, object)

    def __init__(self):
        super().__init__()
        self.listo.connect(lambda funcion, valor, error: funcion(valor, error))

    def __call__(self, tarea, al_terminar):
        def trabajar():
            try:
                self.listo.emit(al_terminar, tarea(), None)
            except Exception as error:  # la ventana debe enterarse de cualquier fallo
                self.listo.emit(al_terminar, None, error)

        threading.Thread(target=trabajar, daemon=True).start()


class VentanaQR(QDialog):
    """El QR y, cuando llega una solicitud, los botones de aprobar o rechazar."""

    def __init__(self, padre, servidores, fondo):
        super().__init__(padre)
        self.panel, self.movil = servidores
        self.fondo, self.url, self.solicitud = fondo, "", None
        self.setWindowTitle(tr("Emparejar nuevo dispositivo"))
        self.setMinimumWidth(420)
        orden = QVBoxLayout(self)
        self.titulo, self.qr, self.detalle = texto("", "seccion"), QLabel(), texto("", "suave")
        self.copiar = boton("Copiar enlace", "copiar",
                            lambda: QApplication.clipboard().setText(self.url))
        self.aprobar = boton("Aprobar", "mas", lambda: self.resolver(True))
        self.rechazar = boton("Rechazar", "cerrar", lambda: self.resolver(False), "peligro", ROJO)
        for pieza in (self.titulo, self.qr, self.detalle, self.copiar, self.aprobar, self.rechazar):
            if isinstance(pieza, QLabel):
                pieza.setAlignment(Qt.AlignCenter)
                pieza.setWordWrap(True)
            orden.addWidget(pieza)
        threading.Thread(target=self.movil.serve_forever, daemon=True).start()
        self.reloj = QTimer(self, timeout=self.pintar)
        self.reloj.start(1000)
        self.finished.connect(self.cerrar)
        self.pintar()

    def pintar(self):
        s = self.panel.buzon.ver()
        pendiente = bool(s and s.estado == "pendiente")
        self.solicitud = s if pendiente else None
        for b in (self.aprobar, self.rechazar):
            b.setVisible(pendiente)
        self.qr.setVisible(not pendiente)
        self.copiar.setVisible(not pendiente)
        if pendiente:
            self.titulo.setText(tr("¿Emparejar este dispositivo?"))
            self.detalle.setText(f"{s.nombre} · {tr(TIPOS.get(s.tipo, 'Dispositivo'))} · {s.ip}\n"
                                 + tr("Podrá controlar este PC. Aprueba solo si acabas de enviar tú el PIN."))
            return
        url = self.panel.url()
        if url != self.url:
            self.url, datos = url, io.BytesIO()
            segno.make(url).save(datos, kind="png", scale=7, border=3, light="white")
            mapa = QPixmap()
            mapa.loadFromData(datos.getvalue())
            self.qr.setPixmap(mapa)
        self.titulo.setText(tr("Escanea o comparte el enlace"))
        ultimo = {"ok": "Emparejado. Vuelve a Moonlight.", "fallo": "No se pudo emparejar.",
                  "enviando": "Emparejando…"}.get(s.estado if s else "", "")
        self.detalle.setText(f"{tr(ultimo)}\n{url}\n{tr('El otro dispositivo necesita Tailscale.')}".strip())

    def resolver(self, aprobar):
        if self.solicitud:
            ident = self.solicitud.id
            self.fondo(lambda: self.panel.resolver(ident, aprobar), lambda *_: None)

    def cerrar(self):
        self.reloj.stop()
        self.panel.buzon.cancelar()

        def apagar():
            self.movil.shutdown()
            self.movil.server_close()
            self.panel.server_close()

        threading.Thread(target=apagar, daemon=True).start()
        self.parent().qr = None


class Servicio:
    """Tarjeta de Tailscale o Sunshine."""

    def __init__(self, ventana, programa):
        self.ventana, self.programa, self.estado = ventana, programa, None
        self.marco, fila = caja(QHBoxLayout, "tarjeta", 18, 14)
        ficha, dentro = caja(nombre="ficha", margen=10)
        dentro.addWidget(imagen(QPixmap(str(RECURSOS / f"i_{programa}.png"))))
        fila.addWidget(ficha)
        columna = QVBoxLayout()
        arriba = QHBoxLayout()
        arriba.addWidget(texto(programa.title(), "seccion"))
        self.pastilla = texto("Revisando…", "gris")
        arriba.addWidget(self.pastilla)
        arriba.addStretch()
        columna.addLayout(arriba)
        self.detalle = texto("", "suave")
        columna.addWidget(self.detalle)
        fila.addLayout(columna, 1)
        self.boton = boton("Configurar", "engranaje", self.pulsar)
        fila.addWidget(self.boton)

    def pintar(self, estado, detalle):
        self.estado = estado
        explicacion, etiqueta = guia.PASOS.get((self.programa, estado), (None, None))
        marcar(self.pastilla, "● " + tr(NOMBRE_LISTO[self.programa]) if estado == "listo"
               else tr(explicacion or "Desconocido"), estado == "listo")
        self.detalle.setText(tr(detalle))
        poner(self.boton, etiqueta or "Configurar")
        self.boton.setEnabled(not self.ventana.ocupado)

    def pulsar(self):
        if self.estado == "listo":
            webbrowser.open("https://login.tailscale.com/admin/machines"
                            if self.programa == "tailscale" else config.SUNSHINE_URL)
        elif self.estado:
            self.ventana.reparar(self.programa, self.estado)


class Ventana(QMainWindow):
    def __init__(self):
        super().__init__()
        self.fondo, self.qr, self.ocupado, self.hay_nueva = Fondo(), None, False, False
        self.estados, self.revisando, self.dibujada = {}, False, None
        self.setWindowTitle(f"TwilightPair {config.VERSION}")
        self.setWindowIcon(QIcon(str(RECURSOS / "logo.png")))
        raiz, orden = caja(nombre="fondo", hueco=0)
        self.setCentralWidget(raiz)

        # Cabecera: título y estado a la izquierda, logo centrado.
        cabecera, fila = caja(QHBoxLayout, "cabecera", 16)
        izquierda = QHBoxLayout()
        izquierda.addWidget(texto("Panel de Control", "titulo"))
        self.general = texto("Revisando…", "gris")
        izquierda.addWidget(self.general)
        izquierda.addStretch()
        fila.addLayout(izquierda, 1)
        fila.addWidget(imagen(QPixmap(str(RECURSOS / "logo.png")).scaledToHeight(
            56, Qt.SmoothTransformation)))
        fila.addStretch(1)
        self.app_nueva = None
        self.boton_app = boton("", "actualizar", self.pulsar_app)
        self.estado_app = "Revisando…"
        fila.addWidget(self.boton_app)
        # Botón con menú: así tiene el mismo aspecto redondeado que el resto.
        self.selector = QPushButton(f"{idiomas.IDIOMAS[idiomas.actual]}  ▾")
        self.selector.setCursor(Qt.PointingHandCursor)
        menu = QMenu(self.selector)
        menu.setWindowFlags(menu.windowFlags() | Qt.FramelessWindowHint | Qt.NoDropShadowWindowHint)
        menu.setAttribute(Qt.WA_TranslucentBackground)  # sin esquinas blancas
        for codigo, nombre_idioma in idiomas.IDIOMAS.items():
            menu.addAction(nombre_idioma, lambda c=codigo: self.cambiar_idioma(c))
        self.selector.clicked.connect(lambda _=False: menu.popup(self.selector.mapToGlobal(
            self.selector.rect().bottomLeft())))
        fila.addWidget(self.selector)
        orden.addWidget(cabecera)

        cuerpo, vertical = caja(margen=24, hueco=18)
        orden.addWidget(cuerpo, 1)
        vertical.addWidget(texto("Servicios", "seccion"))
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
        reloj = QTimer(self)  # la configuración ocurre en otra ventana: volvemos a mirar
        reloj.timeout.connect(self.comprobar_sistema)
        reloj.start(15000)
        self.almacen, self.guardada = None, None
        self.fondo(self.leer_sesion, self.poner_sesion)
        raiz.setFocusPolicy(Qt.ClickFocus)
        raiz.setFocus()

    # Actualizaciones de la propia TwilightPair.
    def comprobar_sistema(self):
        self.fondo(sistema_listo.configurado, self.pintar_sistema)

    def pintar_sistema(self, listo, error):
        if error:
            return  # sin respuesta fiable, dejamos el botón como estaba
        poner(self.boton_config, f"{config.SISTEMA} configurado" if listo
              else f"⚠ Configurar {config.SISTEMA}")
        self.boton_config.setObjectName("hecho" if listo else "aviso")
        self.boton_config.style().unpolish(self.boton_config)
        self.boton_config.style().polish(self.boton_config)

    def pintar_app(self):
        self.boton_app.setText(f"{tr('Actualizar TwilightPair')} v{self.app_nueva['version']}"
                               if self.app_nueva else f"v{config.VERSION} · {tr(self.estado_app)}")

    def comprobar_app(self):
        self.estado_app = "Revisando…"
        self.pintar_app()
        self.fondo(actualizador.buscar, self.avisar_app)

    def avisar_app(self, nueva, error):
        self.app_nueva = nueva
        self.estado_app = "No se pudo comprobar" if error else "Al día"
        self.pintar_app()

    def pulsar_app(self):
        if self.app_nueva:
            self.actualizar_app()
        else:
            self.comprobar_app()

    # Sesión guardada. El almacén puede pedir desbloqueo, así que va en otro hilo.
    def leer_sesion(self):
        almacen = llavero.abrir()
        return almacen, llavero.leer(almacen) if almacen else None

    def poner_sesion(self, valor, error):
        self.almacen, datos = valor or (None, None)
        self.recordar.setEnabled(bool(self.almacen))
        self.olvidar.setEnabled(bool(self.almacen))
        self.sin_llavero.setVisible(not self.almacen)
        if datos and not (self.usuario.text() or self.clave.text()):
            self.guardada = datos
            self.usuario.setText(datos[0])
            self.clave.setText(datos[1])
            self.recordar.setChecked(True)
            self.cargar_dispositivos()

    def pulsar_recordar(self, marcada):
        if marcada:
            self.cargar_dispositivos()  # solo se guarda si Sunshine acepta los datos
        else:
            self.borrar_sesion()

    def borrar_sesion(self):
        self.guardada = None
        if self.almacen:
            self.fondo(lambda: llavero.olvidar(self.almacen),
                       lambda _, error: error and self.avisar(str(error)))

    def olvidar_sesion(self):
        self.recordar.setChecked(False)
        self.borrar_sesion()
        self.usuario.clear()
        self.clave.clear()
        self.dibujada = None
        self.cuenta.setText("")
        self.vaciar(tr("Escribe tu usuario y contraseña para verlos."))

    def guardar_sesion(self, credenciales):
        if self.almacen and self.recordar.isChecked() and credenciales != self.guardada:
            self.guardada = credenciales

            def terminar(_, error):
                if error:
                    self.guardada = None
                    self.recordar.setChecked(False)
                    self.avisar(str(error))

            self.fondo(lambda: llavero.guardar(self.almacen, *credenciales), terminar)

    def actualizar_app(self):
        if not actualizador.empaquetada():  # desde el código no hay nada que sustituir
            return webbrowser.open(actualizador.PAGINA)
        if self.ocupado or self.qr or QMessageBox.question(
                self, "TwilightPair", f"v{self.app_nueva['version']}: " + tr(
                    "TwilightPair se descargará y se reiniciará. ¿Continuar?")) != QMessageBox.Yes:
            return
        self.ocupado = True
        self.boton_app.setEnabled(False)
        self.boton_app.setText(tr("Descargando…"))

        def terminar(_, error):
            if not error:
                return QApplication.quit()
            self.ocupado = False
            self.boton_app.setEnabled(True)
            self.pintar_app()
            self.avisar(f"{tr('No se pudo actualizar TwilightPair.')}\n{error}")

        self.fondo(lambda: actualizador.instalar(self.app_nueva), terminar)

    def cambiar_idioma(self, codigo):
        idiomas.cambiar(codigo)
        self.selector.setText(f"{idiomas.IDIOMAS[codigo]}  ▾")
        for pieza in (self.findChildren(QLabel) + self.findChildren(QPushButton)
                      + self.findChildren(QCheckBox)):
            if pieza.property("es"):
                pieza.setText(tr(pieza.property("es")))
        self.pintar_app()
        self.dibujada = None  # obliga a redibujar la lista en el idioma nuevo
        self.revisar()

    def credenciales(self):
        marco, orden = caja(nombre="tarjeta", margen=22)
        orden.addWidget(texto("Credenciales de Sunshine", "seccion"))
        campos = []
        for titulo, nombre, extra in (("Usuario de Sunshine", "usuario", "copiar"),
                                      ("Contraseña", "candado", "ojo")):
            orden.addWidget(texto(titulo))
            campo, fila = caja(QHBoxLayout, "campo")
            fila.setContentsMargins(12, 0, 8, 0)
            fila.addWidget(imagen(dibujo(nombre, SUAVE)))
            entrada = QLineEdit()
            entrada.editingFinished.connect(self.cargar_dispositivos)
            fila.addWidget(entrada, 1)
            b = boton("", extra, clase="plano")
            b.setToolTip(tr("Copiar usuario" if extra == "copiar" else "Mostrar u ocultar"))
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
        llave.setPixmap(QPixmap(str(RECURSOS / "llave.png")).scaled(
            18, 18, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        sesion.addWidget(llave)
        sesion.addWidget(texto("Recordar sesión"), 1)
        self.recordar.clicked.connect(self.pulsar_recordar)  # "clicked": solo si lo pulsas tú
        self.olvidar = boton("Olvidar sesión", "papelera", self.olvidar_sesion, "peligro", ROJO)
        self.recordar.setEnabled(False)
        self.olvidar.setEnabled(False)
        sesion.addWidget(self.recordar)
        sesion.addSpacing(12)
        sesion.addWidget(self.olvidar)
        orden.addLayout(sesion)
        self.sin_llavero = texto("No hay un llavero del sistema disponible para guardar la sesión.", "suave")
        self.sin_llavero.setWordWrap(True)
        self.sin_llavero.hide()
        orden.addWidget(self.sin_llavero)
        fila = QHBoxLayout()
        self.boton_config = boton(f"Configurar {config.SISTEMA}",
                                  "linux" if config.LINUX else "windows", self.configurar)
        fila.addWidget(self.boton_config, 1)
        self.actualizar = boton("Sunshine: sin actualizaciones", "actualizar", self.pulsar_actualizar)
        fila.addWidget(self.actualizar, 1)
        orden.addSpacing(8)
        orden.addLayout(fila)
        orden.addStretch()
        return marco

    def emparejados(self):
        marco, orden = caja(nombre="tarjeta", margen=22)
        titulo = QHBoxLayout()
        titulo.addWidget(imagen(dibujo("dispositivo")))
        titulo.addWidget(texto("Dispositivos emparejados", "seccion"), 1)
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
        self.nuevo = boton("Emparejar nuevo dispositivo", "mas", self.emparejar)
        fila.addWidget(self.nuevo, 1)
        fila.addWidget(boton("Cancelar solicitud", "cerrar", self.cancelar, "peligro", ROJO))
        orden.addLayout(fila)
        self.vaciar("Escribe tu usuario y contraseña para verlos.")
        return marco

    def sunshine(self):
        return Sunshine(config.SUNSHINE_URL, self.usuario.text(), self.clave.text())

    def avisar(self, mensaje):
        QMessageBox.warning(self, "TwilightPair", tr(mensaje))

    # Estado de los servicios y lista de dispositivos.
    def revisar(self):
        if self.revisando:
            return
        self.revisando = True

        def mirar():
            estados = guia.revisar()
            try:
                ip = tailscale.obtener_datos()[1]
            except tailscale.ErrorTailscale:
                ip = ""
            return estados, ip

        def pintar(valor, error):
            self.revisando = False
            self.estados, ip = valor or ({}, "")
            detalles = {"tailscale": ip, "sunshine": "Servidor de streaming activo"
                        if self.estados.get("sunshine") == "listo" else ""}
            for programa, servicio in self.servicios.items():
                servicio.pintar(self.estados.get(programa), detalles[programa])
            listo = set(self.estados.values()) == {"listo"}
            marcar(self.general, tr("En línea / Listo" if listo else "Falta preparar"), listo)
            self.cargar_dispositivos()

        self.fondo(mirar, pintar)

    def cargar_dispositivos(self):
        if not (self.usuario.text() and self.clave.text()):
            return
        credenciales = (self.usuario.text(), self.clave.text())
        # Una contraseña que ya falló no se reintenta sola.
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
                    if credenciales == self.guardada:  # ya no vale: se olvida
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
            return  # nada cambió: así la lista no salta al desplazarla
        self.cuenta.setText(f"({len(clientes)})")
        self.vaciar("" if clientes else "No hay ninguno.")
        self.dibujada = huella
        for cliente in clientes:
            nombre, ip, tipo = partes(cliente.get("name"))
            marco, fila = caja(QHBoxLayout, "fila", 14, 14)
            fila.addWidget(imagen(dibujo(tipo or "dispositivo", tam=28)))
            columna = QVBoxLayout()
            columna.addWidget(texto(nombre, traducir=False))
            columna.addWidget(texto(" • ".join(filter(None, (tr(TIPOS.get(tipo, "Dispositivo")), ip))),
                                    "suave"))
            fila.addLayout(columna, 1)
            activo = ip in conectados
            fila.addWidget(texto("Conectado" if activo else "Emparejado",
                                 "verde" if activo else "gris"))
            fila.addWidget(boton("Desemparejar", "papelera",
                                 lambda c=cliente, n=nombre: self.desemparejar(c, n), "peligro", ROJO))
            self.lista.addWidget(marco)
        if clientes:
            self.lista.addStretch()

    def desemparejar(self, cliente, nombre):
        if QMessageBox.question(self, "TwilightPair", f"{tr('Desemparejar')} {nombre}?") != QMessageBox.Yes:
            return
        sunshine = self.sunshine()

        def terminar(_, error):
            if error:
                self.avisar(str(error))
            self.cargar_dispositivos()

        self.fondo(lambda: sunshine.desemparejar(cliente["uuid"]), terminar)

    # Emparejar y cancelar.
    def emparejar(self):
        if self.qr:
            return self.qr.raise_()
        if set(self.estados.values()) != {"listo"}:
            return self.avisar("Antes tienen que estar listos Tailscale y Sunshine.")
        sunshine = self.sunshine()
        self.rechazadas = None
        self.nuevo.setEnabled(False)

        def preparar():
            sunshine.pendientes()  # comprueba las credenciales
            nombre, ip = tailscale.obtener_datos()
            return crear_servidores(Sesion(config.CADUCIDAD_SEGUNDOS), sunshine,
                                    nombre, ip, config.PUERTO)

        def abrir(servidores, error):
            self.nuevo.setEnabled(True)
            if error:
                return self.avisar(str(error))
            self.qr = VentanaQR(self, servidores, self.fondo)
            self.qr.show()

        self.fondo(preparar, abrir)

    def cancelar(self):
        sunshine = self.sunshine()
        if self.qr:
            self.qr.panel.buzon.cancelar()

        def terminar(cuantas, error):
            if error:
                return self.avisar(f"{error}\n{tr('Revisa usuario y contraseña.')}")
            QMessageBox.information(self, "TwilightPair", tr("Solicitud cancelada." if cuantas
                                    else "Sunshine no tenía solicitudes pendientes."))

        self.fondo(sunshine.cancelar_pendientes, terminar)

    # Instalar, configurar y actualizar.
    def configurar(self):
        if config.LINUX:
            return self.fondo(lambda: linux.configurar(config.PUERTO),
                              lambda ok, _: ok or self.avisar("No se pudo completar la configuración."))
        if not configurar.lanzar(config.PUERTO):
            self.avisar("Windows no concedió el permiso.")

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
                self.avisar("No se pudo instalar. Mira los mensajes de la terminal.")

        ejecutar = lambda orden: subprocess.run(orden, creationflags=CONSOLA)
        self.fondo((lambda: linux.instalar(programa)) if config.LINUX
                   else lambda: instalador.instalar(programa, ejecutar), terminar)

    def buscar_actualizacion(self):
        poner(self.actualizar, "Sunshine: buscando…")
        self.actualizar.setEnabled(False)

        def pintar(hay, error):
            self.hay_nueva = bool(hay)
            poner(self.actualizar, "Actualizar Sunshine" if hay else
                                    "Sunshine: no se pudo comprobar" if error or hay is None
                                    else "Sunshine: sin actualizaciones")
            self.actualizar.setEnabled(True)

        self.fondo(linux.hay_actualizacion if config.LINUX
                   else actualizaciones.hay_actualizacion, pintar)

    def pulsar_actualizar(self):
        if not self.hay_nueva:
            return self.buscar_actualizacion()
        aviso = tr("Actualizar cortará la transmisión en curso. ¿Continuar?")
        if config.LINUX and shutil.which("pacman"):
            aviso += "\n" + tr("En Arch se actualizará todo el sistema.")
        if self.ocupado or QMessageBox.question(self, "TwilightPair", aviso) != QMessageBox.Yes:
            return
        self.ocupado = True
        poner(self.actualizar, "Actualizando…")
        self.actualizar.setEnabled(False)

        def terminar(ok, _):
            self.ocupado = False
            if not ok:
                self.avisar("No se pudo actualizar Sunshine.")
            self.buscar_actualizacion()

        ejecutar = lambda orden: subprocess.run(orden, creationflags=CONSOLA)
        self.fondo(linux.actualizar if config.LINUX
                   else lambda: actualizaciones.actualizar(ejecutar), terminar)


def main():
    # Un .exe sin consola no tiene dónde escribir: sin esto, print() fallaría.
    if sys.stdout is None:
        sys.stdout = sys.stderr = open(os.devnull, "w", encoding="utf-8")
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    # Paleta oscura: las ventanas emergentes no siempre obedecen la hoja de estilos.
    app.setPalette(QPalette(QColor("#2d3038"), QColor("#22252b")))
    actualizador.limpiar()
    app.setStyleSheet(HOJA)
    app.setDesktopFileName("twilight")
    ventana = Ventana()
    ventana.resize(1180, 720)
    ventana.show()
    sys.exit(app.exec())
