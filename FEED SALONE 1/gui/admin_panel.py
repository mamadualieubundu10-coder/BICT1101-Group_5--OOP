"""Admin 'Users' tab: add users, change roles, reset passwords, and more."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PyQt6.QtWidgets import (
    QAbstractItemView, QComboBox, QDialog, QFormLayout, QHBoxLayout,
    QHeaderView, QInputDialog, QLabel, QLineEdit, QMessageBox, QPushButton,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

import auth


class UserDialog(QDialog):
    """Form for adding a new user."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Add User")
        self.setModal(True)
        self.setMinimumWidth(380)

        self.username_input = QLineEdit()
        self.full_name_input = QLineEdit()
        self.role_input = QComboBox()
        self.role_input.addItems(auth.ROLES)
        self.role_input.setCurrentText("officer")
        self.password_input = QLineEdit()
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.confirm_input = QLineEdit()
        self.confirm_input.setEchoMode(QLineEdit.EchoMode.Password)

        form = QFormLayout()
        form.addRow("Username:", self.username_input)
        form.addRow("Full name:", self.full_name_input)
        form.addRow("Role:", self.role_input)
        form.addRow("Password:", self.password_input)
        form.addRow("Confirm password:", self.confirm_input)

        self.error_label = QLabel("")
        self.error_label.setStyleSheet("color: #B3261E;")
        self.error_label.setWordWrap(True)

        save = QPushButton("Create User")
        save.setDefault(True)
        save.clicked.connect(self.save)
        cancel = QPushButton("Cancel")
        cancel.setObjectName("secondary")
        cancel.clicked.connect(self.reject)
        buttons = QHBoxLayout()
        buttons.addStretch()
        buttons.addWidget(save)
        buttons.addWidget(cancel)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(self.error_label)
        layout.addLayout(buttons)

    def save(self):
        if self.password_input.text() != self.confirm_input.text():
            self.error_label.setText("The passwords do not match.")
            return
        # The admin gives the new user their starting password.
        ok, message = auth.create_user(
            self.username_input.text(), self.full_name_input.text(),
            self.password_input.text(), self.role_input.currentText(),
            must_change=True)
        if not ok:
            self.error_label.setText(message)
            return
        self.accept()


class AdminPanel(QWidget):
    """User management page. Only shown to administrators."""

    def __init__(self, current_user, parent=None):
        super().__init__(parent)
        self.current_user = current_user
        self.rows = []

        title = QLabel("User Management")
        title.setObjectName("pageTitle")
        info = QLabel(
            f"Signed in as {current_user['username']} (admin). Roles: "
            "admin = everything, officer = add and edit records, "
            "viewer = read-only.")
        info.setWordWrap(True)

        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(
            ["ID", "Username", "Full Name", "Role", "Active", "Created"])
        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch)
        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers)

        buttons = QHBoxLayout()
        for text, handler, style in (
                ("Add User", self.add_user, None),
                ("Change Role", self.change_role, None),
                ("Reset Password", self.reset_password, None),
                ("Enable / Disable", self.toggle_active, "secondary"),
                ("Delete", self.delete_user, "danger"),
                ("Refresh", self.load_users, "secondary")):
            btn = QPushButton(text)
            if style:
                btn.setObjectName(style)
            btn.clicked.connect(handler)
            buttons.addWidget(btn)
        buttons.addStretch()

        layout = QVBoxLayout(self)
        layout.addWidget(title)
        layout.addWidget(info)
        layout.addWidget(self.table)
        layout.addLayout(buttons)
        self.load_users()

    # ------------------------------ helpers ------------------------------
    def load_users(self, *_args):
        self.rows = auth.list_users()
        self.table.setRowCount(len(self.rows))
        for r, user in enumerate(self.rows):
            values = [user["id"], user["username"], user["full_name"],
                      user["role"], "Yes" if user["is_active"] else "No",
                      str(user["created_at"])[:16]]
            for c, value in enumerate(values):
                self.table.setItem(r, c, QTableWidgetItem(str(value)))

    def selected_user(self, allow_self=False):
        """The selected user dict, or None (after telling the admin why)."""
        row = self.table.currentRow()
        if row < 0 or row >= len(self.rows):
            QMessageBox.information(self, "Users", "Select a user first.")
            return None
        user = self.rows[row]
        if not allow_self and user["id"] == self.current_user["id"]:
            QMessageBox.information(
                self, "Users",
                "You cannot do this to your own account here. "
                "Use Account > Change Password for your password.")
            return None
        return user

    def _report(self, result):
        ok, message = result
        if not ok:
            QMessageBox.warning(self, "Users", message)
        self.load_users()

    # ------------------------------ actions ------------------------------
    def add_user(self):
        if UserDialog(self).exec() == QDialog.DialogCode.Accepted:
            self.load_users()

    def change_role(self):
        user = self.selected_user()
        if user is None:
            return
        current = auth.ROLES.index(user["role"])
        role, ok = QInputDialog.getItem(
            self, "Change Role", f"New role for {user['username']}:",
            auth.ROLES, current, False)
        if ok:
            self._report(auth.set_role(user["id"], role))

    def reset_password(self):
        user = self.selected_user()
        if user is None:
            return
        password, ok = QInputDialog.getText(
            self, "Reset Password",
            f"New password for {user['username']}:",
            QLineEdit.EchoMode.Password)
        if ok:
            self._report(auth.reset_password(user["id"], password))

    def toggle_active(self):
        user = self.selected_user()
        if user is None:
            return
        self._report(auth.set_active(user["id"], not user["is_active"]))

    def delete_user(self):
        user = self.selected_user()
        if user is None:
            return
        answer = QMessageBox.question(
            self, "Delete user",
            f"Delete {user['username']}? This cannot be undone.")
        if answer == QMessageBox.StandardButton.Yes:
            self._report(auth.delete_user(user["id"]))
