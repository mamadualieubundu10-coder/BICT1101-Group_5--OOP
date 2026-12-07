"""Adds the login screen and role checks to gui/main_windows.py.

Run once from the project root:   python apply_login_patch.py
It makes a backup (gui/main_windows.py.bak) first. If any part of your file
does not match what this script expects, it changes nothing and says which part.
"""
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
TARGET = os.path.join(ROOT, "gui", "main_windows.py")

EDITS = [
    # 1. imports
    ("from PyQt6.QtCore import Qt, QDate\n",
     "from PyQt6.QtCore import Qt, QDate\nfrom PyQt6.QtGui import QAction\n"),
    ("import database\nfrom models.farmer import Farmer\n",
     "import auth\nimport database\n"
     "from admin_panel import AdminPanel\n"
     "from login_dialog import ChangePasswordDialog, LoginDialog\n"
     "from models.farmer import Farmer\n"),
    ("sys.path.insert(0, os.path.dirname(GUI_DIR))\n",
     "sys.path.insert(0, os.path.dirname(GUI_DIR))\nsys.path.insert(0, GUI_DIR)\n"),

    # 2. MainWindow takes the logged-in user
    ("    def __init__(self):\n"
     "        super().__init__()\n"
     "        self.setWindowTitle(\"Feed Salone - Crop Yield System\")\n",
     "    def __init__(self, user):\n"
     "        super().__init__()\n"
     "        self.user = user\n"
     "        self.logged_out = False\n"
     "        self.harvest_buttons = []\n"
     "        self.setWindowTitle(\n"
     "            f\"Feed Salone - Crop Yield System  |  \"\n"
     "            f\"{user['full_name']} ({user['role']})\")\n"),

    # 3. tabs depend on the role
    ("        self.tabs.addTab(self._build_farmer_form(), \"Add Farmer\")\n"
     "        self.tabs.addTab(self._build_harvest_tab(), \"Harvests\")\n",
     "        if auth.can_edit(user):\n"
     "            self.tabs.addTab(self._build_farmer_form(), \"Add Farmer\")\n"
     "        self.tabs.addTab(self._build_harvest_tab(), \"Harvests\")\n"
     "        if auth.is_admin(user):\n"
     "            self.tabs.addTab(AdminPanel(user), \"Users\")\n"
     "        for btn in self.harvest_buttons:\n"
     "            btn.setEnabled(auth.can_edit(user))\n"
     "        self._build_menu()\n"),

    # 4. remember the Add / Update / Delete buttons so viewers can't use them
    ("            btn.clicked.connect(handler)\n"
     "            buttons.addWidget(btn)\n",
     "            btn.clicked.connect(handler)\n"
     "            if text in (\"Add\", \"Update\", \"Delete\"):\n"
     "                self.harvest_buttons.append(btn)\n"
     "            buttons.addWidget(btn)\n"),

    # 5. Account menu
    ("    def refresh_all(self, *_args):\n",
     "    # ------------------------- Account menu -------------------------\n"
     "    def _build_menu(self):\n"
     "        menu = self.menuBar().addMenu(\"Account\")\n"
     "        change = QAction(\"Change Password\", self)\n"
     "        change.triggered.connect(self.change_password)\n"
     "        logout = QAction(\"Log Out\", self)\n"
     "        logout.triggered.connect(self.log_out)\n"
     "        menu.addAction(change)\n"
     "        menu.addAction(logout)\n"
     "\n"
     "    def change_password(self):\n"
     "        ChangePasswordDialog(self.user, self).exec()\n"
     "\n"
     "    def log_out(self):\n"
     "        self.logged_out = True\n"
     "        self.close()\n"
     "\n"
     "    def refresh_all(self, *_args):\n"),

    # 6. login screen before the main window
    ("    window = MainWindow()\n"
     "    window.show()\n"
     "    sys.exit(app.exec())\n",
     "    if conn is None:\n"
     "        sys.exit(1)\n"
     "    auth.create_users_table()\n"
     "    auth.ensure_default_admin()\n"
     "\n"
     "    while True:\n"
     "        login = LoginDialog()\n"
     "        if login.exec() != QDialog.DialogCode.Accepted:\n"
     "            break\n"
     "        window = MainWindow(login.user)\n"
     "        window.show()\n"
     "        app.exec()\n"
     "        if not window.logged_out:\n"
     "            break\n"
     "    sys.exit(0)\n"),
]


def main():
    with open(TARGET, "r", encoding="utf-8", newline="") as f:
        raw = f.read()
    crlf = "\r\n" in raw
    text = raw.replace("\r\n", "\n")

    if "import auth\n" in text:
        print("gui/main_windows.py already has the login feature. Nothing to do.")
        return

    for number, (old, new) in enumerate(EDITS, start=1):
        found = text.count(old)
        if found != 1:
            print(f"Edit {number} not applied: expected 1 match, found {found}.")
            print("Nothing was changed. Your main_windows.py differs from the "
                  "expected version; see the manual steps.")
            print("Looking for:\n" + old)
            sys.exit(1)
        text = text.replace(old, new)

    with open(TARGET + ".bak", "w", encoding="utf-8", newline="") as f:
        f.write(raw)
    with open(TARGET, "w", encoding="utf-8", newline="\r\n" if crlf else "\n") as f:
        f.write(text)
    print("Done. Backup saved as gui/main_windows.py.bak")


if __name__ == "__main__":
    main()
