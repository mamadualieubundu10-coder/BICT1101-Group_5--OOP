"""Feed Salone Crop Yield System - PyQt6 GUI.

Run this file from PyCharm (right-click -> Run). It uses database.py and
models/farmer.py from the project root, and gui/style.qss for the look.
"""
import os
import sys

# Allow importing database.py and models/ from the project root.
GUI_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(GUI_DIR))
sys.path.insert(0, GUI_DIR)

from PyQt6.QtCore import Qt, QDate
from PyQt6.QtGui import QAction
from PyQt6.QtWidgets import (
    QAbstractItemView, QApplication, QComboBox, QDateEdit, QDialog,
    QDialogButtonBox, QDoubleSpinBox, QFormLayout, QFrame, QHBoxLayout,
    QHeaderView, QLabel, QLineEdit, QMainWindow, QMessageBox, QPushButton,
    QTabWidget, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

import auth
import database
from admin_panel import AdminPanel
from login_dialog import ChangePasswordDialog, LoginDialog
from models.farmer import Farmer

DISTRICTS = ["Freetown", "Bo", "Kenema", "Makeni", "Kono"]
CROPS = ["Rice", "Cassava", "MaizeCrop", "Groundnut", "Sweet Potato", "Onion", "Pepper", "Okra"]
ALL = "All Districts"


def make_card(caption):
    """Dashboard card: returns (frame, value_label)."""
    card = QFrame()
    card.setObjectName("card")
    layout = QVBoxLayout(card)
    value = QLabel("0")
    value.setObjectName("cardValue")
    title = QLabel(caption)
    title.setObjectName("cardTitle")
    layout.addWidget(value)
    layout.addWidget(title)
    return card, value


def to_qdate(d):
    return QDate(d.year, d.month, d.day)


class HarvestDialog(QDialog):
    """Pop-up used for both Add Harvest and Update Harvest."""

    def __init__(self, crops, parent=None, harvest=None):
        super().__init__(parent)
        self.setWindowTitle("Update Harvest" if harvest else "Add Harvest")
        self.setMinimumWidth(400)
        form = QFormLayout(self)

        self.crop_box = QComboBox()
        for c in crops:
            self.crop_box.addItem(
                f"{c['farmer']} - {c['crop_type']} ({c['district']})", c["id"])
        self.yield_box = QDoubleSpinBox()
        self.yield_box.setRange(0.01, 1_000_000)
        self.yield_box.setDecimals(2)
        self.yield_box.setSuffix(" kg")
        self.date_box = QDateEdit(QDate.currentDate())
        self.date_box.setCalendarPopup(True)
        self.date_box.setDisplayFormat("yyyy-MM-dd")

        if harvest:  # editing: crop cannot change
            self.crop_box.setCurrentIndex(
                max(0, self.crop_box.findData(harvest["crop_id"])))
            self.crop_box.setEnabled(False)
            self.yield_box.setValue(float(harvest["yield_kg"]))
            self.date_box.setDate(to_qdate(harvest["harvest_date"]))

        form.addRow("Farmer / Crop", self.crop_box)
        form.addRow("Yield", self.yield_box)
        form.addRow("Harvest date", self.date_box)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok |
                                   QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)

    def values(self):
        return (self.crop_box.currentData(), self.yield_box.value(),
                self.date_box.date().toString("yyyy-MM-dd"))


class MainWindow(QMainWindow):
    def __init__(self, user):
        super().__init__()
        self.user = user
        self.logged_out = False
        self.harvest_buttons = []
        self.setWindowTitle(
            f"Feed Salone - Crop Yield System  |  "
            f"{user['full_name']} ({user['role']})")
        self.resize(1000, 660)
        self.harvest_rows = []

        self.tabs = QTabWidget()
        self.setCentralWidget(self.tabs)
        self.tabs.addTab(self._build_dashboard(), "Dashboard")
        if auth.can_edit(user):
            self.tabs.addTab(self._build_farmer_form(), "Add Farmer")
        self.tabs.addTab(self._build_harvest_tab(), "Harvests")
        if auth.is_admin(user):
            self.tabs.addTab(AdminPanel(user), "Users")
        for btn in self.harvest_buttons:
            btn.setEnabled(auth.can_edit(user))
        self._build_menu()
        self.tabs.currentChanged.connect(lambda _i: self.refresh_all())
        self.refresh_all()

    # ------------------------- Tab 1: Dashboard -------------------------
    def _build_dashboard(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        title = QLabel("Feed Salone")
        title.setObjectName("appTitle")
        subtitle = QLabel("Crop yield monitoring for Sierra Leone farmers")
        subtitle.setObjectName("subtitle")
        cards = QHBoxLayout()
        card1, self.farmers_value = make_card("Total Farmers")
        card2, self.harvest_value = make_card("Total Harvest")
        card3, self.records_value = make_card("Harvest Records")
        for c in (card1, card2, card3):
            cards.addWidget(c)
        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addSpacing(16)
        layout.addLayout(cards)
        layout.addStretch()
        return page

    def update_dashboard(self):
        farmers = database.get_all_farmers()
        harvests = database.get_all_harvests()
        total_kg = sum(float(h["yield_kg"]) for h in harvests)
        self.farmers_value.setText(str(len(farmers)))
        self.harvest_value.setText(f"{total_kg:,.0f} kg")
        self.records_value.setText(str(len(harvests)))

    # ------------------------- Tab 2: Add Farmer -------------------------
    def _build_farmer_form(self):
        page = QWidget()
        outer = QVBoxLayout(page)
        title = QLabel("Register a Farmer")
        title.setObjectName("pageTitle")

        card = QFrame()
        card.setObjectName("card")
        card.setMaximumWidth(560)
        form = QFormLayout(card)
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("Full name")
        self.district_input = QComboBox()
        self.district_input.addItems(DISTRICTS)
        self.phone_input = QLineEdit()
        self.phone_input.setPlaceholderText("+23276123456 or 076123456")
        self.crop_input = QComboBox()
        self.crop_input.addItems(CROPS)
        self.planting_input = QDateEdit(QDate.currentDate())
        self.planting_input.setCalendarPopup(True)
        self.planting_input.setDisplayFormat("yyyy-MM-dd")
        form.addRow("Name", self.name_input)
        form.addRow("District", self.district_input)
        form.addRow("Phone", self.phone_input)
        form.addRow("Crop", self.crop_input)
        form.addRow("Planting date", self.planting_input)

        buttons = QHBoxLayout()
        save_btn = QPushButton("Save Farmer")
        save_btn.clicked.connect(self.save_farmer)
        clear_btn = QPushButton("Clear")
        clear_btn.setObjectName("secondary")
        clear_btn.clicked.connect(self.clear_farmer_form)
        buttons.addWidget(save_btn)
        buttons.addWidget(clear_btn)
        buttons.addStretch()
        form.addRow(buttons)

        outer.addWidget(title)
        outer.addWidget(card)
        outer.addStretch()
        return page

    def save_farmer(self):
        name = self.name_input.text().strip()
        if not name:
            QMessageBox.warning(self, "Missing name", "Please enter a name.")
            return
        try:  # the Farmer model validates the phone number
            farmer = Farmer(name, self.district_input.currentText(),
                            self.phone_input.text())
        except ValueError as error:
            QMessageBox.warning(self, "Invalid phone", str(error))
            return

        farmer_id = database.add_farmer(farmer.name, farmer.district,
                                        farmer.phone)
        if farmer_id is None:
            QMessageBox.warning(
                self, "Not saved",
                "Could not save the farmer. The phone number may already "
                "be registered, or the database is not reachable.")
            return
        crop_id = database.add_crop(
            farmer_id, self.crop_input.currentText(),
            self.planting_input.date().toString("yyyy-MM-dd"))
        farmer.register()
        if crop_id is None:
            QMessageBox.warning(self, "Crop not saved",
                                "Farmer saved, but the crop could not be saved.")
        else:
            QMessageBox.information(self, "Saved",
                                    f"{farmer.name} was registered.")
        self.clear_farmer_form()
        self.refresh_all()

    def clear_farmer_form(self):
        self.name_input.clear()
        self.phone_input.clear()
        self.district_input.setCurrentIndex(0)
        self.crop_input.setCurrentIndex(0)
        self.planting_input.setDate(QDate.currentDate())

    # ------------------------- Tab 3: Harvests -------------------------
    def _build_harvest_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        title = QLabel("Harvest Records")
        title.setObjectName("pageTitle")

        filters = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search farmer, crop or date...")
        self.search_input.textChanged.connect(self.apply_filters)
        self.district_filter = QComboBox()
        self.district_filter.addItems([ALL] + DISTRICTS)
        self.district_filter.currentTextChanged.connect(self.apply_filters)
        filters.addWidget(self.search_input, 1)
        filters.addWidget(self.district_filter)

        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(
            ["ID", "Farmer", "District", "Crop", "Yield (kg)", "Harvest Date"])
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
                ("Add", self.add_harvest, None),
                ("Update", self.update_harvest, None),
                ("Delete", self.delete_harvest, "danger"),
                ("Refresh", self.refresh_all, "secondary")):
            btn = QPushButton(text)
            if style:
                btn.setObjectName(style)
            btn.clicked.connect(handler)
            if text in ("Add", "Update", "Delete"):
                self.harvest_buttons.append(btn)
            buttons.addWidget(btn)
        buttons.addStretch()

        layout.addWidget(title)
        layout.addLayout(filters)
        layout.addWidget(self.table)
        layout.addLayout(buttons)
        return page

    def load_harvests(self):
        self.harvest_rows = database.get_all_harvests()
        self.apply_filters()

    def apply_filters(self, *_args):
        text = self.search_input.text().strip().lower()
        district = self.district_filter.currentText()
        rows = []
        for r in self.harvest_rows:
            if district != ALL and r["district"] != district:
                continue
            haystack = f"{r['farmer']} {r['crop_type']} {r['harvest_date']}"
            if text and text not in haystack.lower():
                continue
            rows.append(r)

        self.table.setRowCount(len(rows))
        for i, r in enumerate(rows):
            values = [r["id"], r["farmer"], r["district"], r["crop_type"],
                      f"{float(r['yield_kg']):,.2f}", str(r["harvest_date"])]
            for j, value in enumerate(values):
                item = QTableWidgetItem(str(value))
                item.setData(Qt.ItemDataRole.UserRole, r)
                self.table.setItem(i, j, item)
        self.statusBar().showMessage(f"{len(rows)} harvest record(s) shown")

    def selected_harvest(self):
        row = self.table.currentRow()
        if row < 0:
            QMessageBox.information(self, "Select a row",
                                    "Please click a harvest in the table first.")
            return None
        return self.table.item(row, 0).data(Qt.ItemDataRole.UserRole)

    def add_harvest(self):
        crops = database.get_all_crops()
        if not crops:
            QMessageBox.information(
                self, "No crops yet",
                "Register a farmer with a crop first (Add Farmer tab).")
            return
        dialog = HarvestDialog(crops, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            crop_id, yield_kg, harvest_date = dialog.values()
            if database.add_harvest(crop_id, yield_kg, harvest_date) is None:
                QMessageBox.warning(self, "Not saved", "Harvest was not saved.")
            self.refresh_all()

    def update_harvest(self):
        harvest = self.selected_harvest()
        if harvest is None:
            return
        dialog = HarvestDialog(database.get_all_crops(), self, harvest)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            _crop_id, yield_kg, harvest_date = dialog.values()
            if not database.update_harvest(harvest["id"], yield_kg,
                                           harvest_date):
                QMessageBox.warning(self, "Not updated",
                                    "Harvest was not updated.")
            self.refresh_all()

    def delete_harvest(self):
        harvest = self.selected_harvest()
        if harvest is None:
            return
        answer = QMessageBox.question(
            self, "Delete harvest",
            f"Delete the harvest of {harvest['farmer']} "
            f"({harvest['crop_type']}, {harvest['harvest_date']})?")
        if answer == QMessageBox.StandardButton.Yes:
            if not database.delete_harvest(harvest["id"]):
                QMessageBox.warning(self, "Not deleted",
                                    "Harvest was not deleted.")
            self.refresh_all()

    # ------------------------- Shared -------------------------
    # ------------------------- Account menu -------------------------
    def _build_menu(self):
        menu = self.menuBar().addMenu("Account")
        change = QAction("Change Password", self)
        change.triggered.connect(self.change_password)
        logout = QAction("Log Out", self)
        logout.triggered.connect(self.log_out)
        menu.addAction(change)
        menu.addAction(logout)

    def change_password(self):
        ChangePasswordDialog(self.user, self).exec()

    def log_out(self):
        self.logged_out = True
        self.close()

    def refresh_all(self, *_args):
        self.update_dashboard()
        self.load_harvests()


def main():
    app = QApplication(sys.argv)
    try:
        with open(os.path.join(GUI_DIR, "style.qss"), encoding="utf-8") as f:
            app.setStyleSheet(f.read())
    except OSError as error:
        print(f"[GUI] Could not load style.qss: {error}")

    conn = database.connect()
    if conn is None:
        QMessageBox.warning(
            None, "Database",
            "Cannot connect to PostgreSQL.\nCheck your password in "
            "database.py and that the feed_salone database exists.")
    else:
        conn.close()

    if conn is None:
        sys.exit(1)
    auth.create_users_table()
    auth.ensure_default_admin()

    while True:
        login = LoginDialog()
        if login.exec() != QDialog.DialogCode.Accepted:
            break
        window = MainWindow(login.user)
        window.show()
        app.exec()
        if not window.logged_out:
            break
    sys.exit(0)


if __name__ == "__main__":
    main()