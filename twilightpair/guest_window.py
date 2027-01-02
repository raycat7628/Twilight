"""The "Guests" window and the clock that expels them."""
import time
import webbrowser

import segno
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (QApplication, QDialog, QLabel, QLayout, QLineEdit, QPushButton,
                               QSpinBox, QVBoxLayout)

from . import config, guests, keystore
from .i18n import tr
from .sunshine import Sunshine

ACCOUNT = "tailscale-api"


class Guests:
    def __init__(self, window):
        self.window, self.token, self.busy = window, "", False
        store = keystore.abrir()
        if store:
            try:
                self.token = store.get_password(keystore.SERVICIO, ACCOUNT) or ""
            except Exception:  # a locked keyring must not stop the app
                pass
        QTimer(window, timeout=self.tick).start(10000)

    def remember(self, token):
        self.token = token
        store = keystore.abrir()
        if store:  # otherwise it only lives in memory
            store.set_password(keystore.SERVICIO, ACCOUNT, token)

    def sunshine(self):
        data = self.window.guardada or (self.window.usuario.text(), self.window.clave.text())
        return Sunshine(config.SUNSHINE_URL, *data) if all(data) else None

    def tick(self):
        session = guests.load()
        if session and time.time() >= session["expires"]:
            self.expel()

    def expel(self):
        session = guests.load()
        if not session or self.busy or not self.token:
            return
        self.busy = True

        def done(warning, error):
            self.busy = False
            if error:  # keep the session: the next tick tries again
                session["expires"] = 0
                guests.save(session)
                return
            guests.save(None)
            self.window.dibujada = None
            if warning:
                self.window.avisar(warning)

        self.window.fondo(lambda: guests.expel(session, self.token, self.sunshine()), done)

    def open(self):
        GuestDialog(self).exec()


class GuestDialog(QDialog):
    def __init__(self, owner):
        super().__init__(owner.window)
        self.owner = owner
        self.setWindowTitle(tr("Guests"))
        layout = QVBoxLayout(self)
        # The window follows its content and cannot be squeezed, so the QR stays square.
        layout.setSizeConstraint(QLayout.SetFixedSize)
        self.setMinimumWidth(460)
        note = QLabel(tr("A guest can control this PC. Invite only people you trust."))
        note.setObjectName("alerta")
        note.setWordWrap(True)
        self.token = QLineEdit(owner.token)
        self.token.setEchoMode(QLineEdit.Password)
        self.token.setPlaceholderText(tr("Tailscale API access token"))
        keys = QPushButton(tr("Get a token"))
        keys.clicked.connect(lambda: webbrowser.open("https://login.tailscale.com/admin/settings/keys"))
        self.minutes = QSpinBox()
        self.minutes.setRange(5, 1440)
        self.minutes.setValue(60)
        self.minutes.setSuffix(" min")
        self.invite = QPushButton(tr("Create invitation"))
        self.invite.clicked.connect(self.create)
        self.qr, self.status = QLabel(), QLabel()
        self.qr.setFixedSize(320, 320)
        self.qr.setAlignment(Qt.AlignCenter)
        self.status.setWordWrap(True)
        self.copy = QPushButton(tr("Copy link"))
        self.copy.clicked.connect(lambda: QApplication.clipboard().setText(guests.load()["url"]))
        self.out = QPushButton(tr("Expel guest now"))
        self.out.setObjectName("peligro")
        self.out.clicked.connect(lambda: owner.expel())
        for piece in (note, self.token, keys, self.minutes, self.invite, self.qr,
                      self.status, self.copy, self.out):
            layout.addWidget(piece, 0, Qt.AlignHCenter) if piece is self.qr else layout.addWidget(piece)
        self.shown = None
        QTimer(self, timeout=self.paint).start(1000)
        self.paint()

    def paint(self):
        session = guests.load()
        for piece in (self.qr, self.copy, self.out):
            piece.setVisible(bool(session))
        self.invite.setEnabled(not session)  # one guest at a time
        if not session:
            self.status.setText("")
            return
        left = max(0, int(session["expires"] - time.time()))
        self.status.setText(f"{tr('Time left')}: {left // 60}:{left % 60:02d}\n" + tr(
            "Your friend accepts this link first. Then use Pair new device and send them that link."))
        if self.shown != session["url"]:
            self.shown = session["url"]
            image = QPixmap()
            image.loadFromData(self.png(session["url"]))
            # FastTransformation keeps the squares sharp for the camera.
            self.qr.setPixmap(image.scaled(320, 320, Qt.KeepAspectRatio, Qt.FastTransformation))

    @staticmethod
    def png(url):
        import io
        buffer = io.BytesIO()
        segno.make(url).save(buffer, kind="png", scale=5, border=4)
        return buffer.getvalue()

    def create(self):
        token, minutes = self.token.text().strip(), self.minutes.value()
        if not token:
            return
        self.invite.setEnabled(False)

        def done(_, error):
            if error:
                self.owner.window.avisar(str(error))
            self.paint()

        def work():
            guests.invite(token, minutes)
            self.owner.remember(token)

        self.owner.window.fondo(work, done)
