"""Login window and change-password window for the Feed Salone system."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QCheckBox, QDialog, QFormLayout, QHBoxLayout, QLabel, QLineEdit,
    QMessageBox, QPushButton, QVBoxLayout,
)

import auth

MAX_ATTEMPTS = 5


def _password_field(placeholder=""):
    field = QLineEdit()
    field.setEchoMode(QLineEdit.EchoMode.Password)
    field.setPlaceholderText(placeholder)
    return field


class ChangePasswordDialog(QDialog):
    """Ask for the current password and a new one (typed twice)."""

    def __init__(self, user, parent=None, forced=False):
        super().__init__(parent)
        self.user = user
        self.setWindowTitle("Change Password")
        self.setModal(True)
        self.setMinimumWidth(380)

        layout = QVBoxLayout(self)
        if forced:
            note = QLabel("You must choose a new password before continuing.")
            note.setWordWrap(True)
            layout.addWidget(note)

        form = QFormLayout()
        self.old_input = _password_field()
        self.new_input = _password_field("At least 8 characters, letters and numbers")
        self.confirm_input = _password_field()
        form.addRow("Current password:", self.old_input)
        form.addRow("New password:", self.new_input)
        form.addRow("Confirm new password:", self.confirm_input)
        layout.addLayout(form)

        self.error_label = QLabel("")
        self.error_label.setStyleSheet("color: #B3261E;")
        self.error_label.setWordWrap(True)
        layout.addWidget(self.error_label)

        buttons = QHBoxLayout()
        save = QPushButton("Save")
        save.setDefault(True)
        save.clicked.connect(self.save)
        cancel = QPushButton("Cancel")
        cancel.setObjectName("secondary")
        cancel.clicked.connect(self.reject)
        buttons.addStretch()
        buttons.addWidget(save)
        buttons.addWidget(cancel)
        layout.addLayout(buttons)

    def save(self):
        if self.new_input.text() != self.confirm_input.text():
            self.error_label.setText("The new passwords do not match.")
            return
        ok, message = auth.change_password(
            self.user["id"], self.old_input.text(), self.new_input.text())
        if not ok:
            self.error_label.setText(message)
            return
        self.user["must_change"] = False
        QMessageBox.information(self, "Password", message)
        self.accept()


class LoginDialog(QDialog):
    """Sign-in window. After exec(), `self.user` holds the logged-in user."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Feed Salone - Login")
        self.setModal(True)
        self.setMinimumWidth(400)
        self.user = None
        self.attempts = 0

        title = QLabel("Feed Salone")
        title.setObjectName("pageTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle = QLabel("Crop Yield System - please sign in")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("Username")
        self.password_input = _password_field("Password")
        self.show_password = QCheckBox("Show password")
        self.show_password.toggled.connect(self.toggle_password)

        self.error_label = QLabel("")
        self.error_label.setStyleSheet("color: #B3261E;")
        self.error_label.setWordWrap(True)

        login = QPushButton("Log In")
        login.setDefault(True)
        login.clicked.connect(self.try_login)
        cancel = QPushButton("Cancel")
        cancel.setObjectName("secondary")
        cancel.clicked.connect(self.reject)

        self.username_input.returnPressed.connect(self.password_input.setFocus)
        self.password_input.returnPressed.connect(self.try_login)

        buttons = QHBoxLayout()
        buttons.addStretch()
        buttons.addWidget(login)
        buttons.addWidget(cancel)

        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addWidget(self.username_input)
        layout.addWidget(self.password_input)
        layout.addWidget(self.show_password)
        layout.addWidget(self.error_label)
        layout.addLayout(buttons)

    def toggle_password(self, visible):
        self.password_input.setEchoMode(
            QLineEdit.EchoMode.Normal if visible
            else QLineEdit.EchoMode.Password)

    def try_login(self):
        username = self.username_input.text().strip()
        password = self.password_input.text()
        if not username or not password:
            self.error_label.setText("Enter your username and password.")
            return

        user, message = auth.authenticate(username, password)
        if user is None:
            self.attempts += 1
            left = MAX_ATTEMPTS - self.attempts
            if left <= 0:
                QMessageBox.warning(
                    self, "Login", "Too many failed attempts. Closing.")
                self.reject()
                return
            self.error_label.setText(f"{message} ({left} attempts left)")
            self.password_input.clear()
            self.password_input.setFocus()
            return

        if user["must_change"]:
            dialog = ChangePasswordDialog(user, self, forced=True)
            if dialog.exec() != QDialog.DialogCode.Accepted:
                return  # they must set a new password to continue
        self.user = user
        self.accept()
