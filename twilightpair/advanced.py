"""The "Advanced settings" window."""
from PySide6.QtWidgets import QDialog, QFileDialog, QInputDialog, QLabel, QMessageBox, QPushButton, QVBoxLayout

from . import maintenance
from .i18n import tr


class AdvancedDialog(QDialog):
    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self.setWindowTitle(tr("Advanced settings"))
        layout = QVBoxLayout(self)
        note = QLabel(tr("For emergencies only. Backups are saved in") + f"\n{maintenance.FOLDER}")
        note.setWordWrap(True)
        layout.addWidget(note)
        for text, action, style in (("Reinstall Sunshine from scratch", self.reset, "peligro"),
                                    ("Restore backup", self.restore, "")):
            button = QPushButton(tr(text))
            button.setObjectName(style)
            button.clicked.connect(lambda _=False, a=action: a())
            layout.addWidget(button)

    def reset(self):
        typed, ok = QInputDialog.getText(self, "TwilightPair", tr(
            "This deletes Sunshine's user, settings and pairings, saved session, trusted devices "
            "and TwilightPair firewall rules.\nType RESET to continue:"))
        if ok and typed == "RESET":
            backup = maintenance.new_backup_path()
            # Access is withdrawn first: if a later step fails, nobody stays trusted.
            self.window.olvidar_sesion()
            for device in self.window.confianza.lista():
                self.window.confianza.revocar(device["id"])
            self.start("reset", backup)

    def restore(self):
        path, _ = QFileDialog.getOpenFileName(self, tr("Restore backup"), str(maintenance.FOLDER),
                                              "Backup (*.zip *.tar.gz)")
        if path and QMessageBox.question(self, "TwilightPair", tr(
                "The current Sunshine settings will be replaced. Continue?")) == QMessageBox.Yes:
            self.start("restore", path)

    def start(self, action, backup):
        window = self.window
        if window.ocupado:
            return
        window.ocupado = True

        def done(ok, error):
            window.ocupado = False
            window.comprobar_sistema()
            window.avisar("Done." if ok else "It did not finish. Check the terminal messages.")

        self.close()
        window.fondo(lambda: maintenance.run(action, backup), done)
