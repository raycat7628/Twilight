"""Sunshine's settings in their own process, signed in with the session saved in the system keyring.

The password is never passed between processes or written to a browser profile."""
import sys

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices, QIcon
from PySide6.QtWebEngineCore import QWebEnginePage, QWebEngineProfile, QWebEngineScript
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import QApplication

from . import config, keystore
from .style import RECURSOS

LOCAL = QUrl(config.SUNSHINE_URL)


def es_sunshine(url):
    """Credentials and the self-signed certificate are accepted for this address only."""
    return (url.scheme(), url.host(), url.port()) == (LOCAL.scheme(), LOCAL.host(), LOCAL.port())


# The profile is kept in memory only, so the theme has to be chosen again on every start.
OSCURO = "if (!localStorage.getItem('theme')) localStorage.setItem('theme', 'dark');"


def tema_oscuro(perfil):
    guion = QWebEngineScript()
    guion.setSourceCode(OSCURO)
    guion.setInjectionPoint(QWebEngineScript.DocumentCreation)  # before Sunshine reads it
    guion.setWorldId(QWebEngineScript.MainWorld)
    perfil.scripts().insert(guion)


class Pagina(QWebEnginePage):
    def __init__(self, perfil, padre, sesion):
        super().__init__(perfil, padre)
        self.sesion, self.intentado = sesion, False
        self.authenticationRequired.connect(self.identificar)
        self.certificateError.connect(self.certificado)
        self.loadFinished.connect(self.cargada)
        self.newWindowRequested.connect(lambda p: QDesktopServices.openUrl(p.requestedUrl()))

    def identificar(self, url, autenticador):
        # One try only: a wrong saved password must not loop.
        if es_sunshine(url) and not self.intentado:
            self.intentado = True
            autenticador.setUser(self.sesion[0])
            autenticador.setPassword(self.sesion[1])

    def cargada(self, bien):
        if bien:
            self.intentado = False

    def certificado(self, error):
        if es_sunshine(error.url()):
            error.acceptCertificate()
        else:
            error.rejectCertificate()

    def acceptNavigationRequest(self, url, tipo, principal):
        if es_sunshine(url) or url.scheme() in ("data", "about", "blob"):
            return True
        QDesktopServices.openUrl(url)  # external links go to the real browser
        return False


def main():
    """Exit code 2 tells the panel to use the normal browser instead."""
    almacen = keystore.abrir()
    sesion = keystore.leer(almacen) if almacen else None
    if not sesion:
        sys.exit(2)
    app = QApplication(sys.argv[:1])
    app.styleHints().setColorScheme(Qt.ColorScheme.Dark)  # for the "auto" theme
    app.setWindowIcon(QIcon(str(RECURSOS / "logo.png")))
    perfil = QWebEngineProfile()  # no name: nothing is written to disk
    tema_oscuro(perfil)
    vista = QWebEngineView()
    pagina = Pagina(perfil, vista, sesion)
    vista.setPage(pagina)
    vista.setWindowTitle("Sunshine · TwilightPair")
    vista.resize(1100, 760)
    vista.setUrl(LOCAL)
    vista.show()
    codigo = app.exec()
    del pagina, vista  # the page must go before its profile
    sys.exit(codigo)


if __name__ == "__main__":
    main()
