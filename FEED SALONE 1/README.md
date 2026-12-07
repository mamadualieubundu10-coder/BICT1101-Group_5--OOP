# PROG211 — Feed Salone Crop Yield System

## Group & Course Information
* **Course / Module:** PROG211 — Object-Oriented Programming 1
* **Class:** [BICT1101]
* **Semester:** [3]
* **Lecturer:** [Mr. Alusine T. Lavalie]

* **Group:** 5
### Group Members
| No. | Student Name | Student ID |
| :---: | :--- | :--- |
| 1 | [Mamadu A Bundu] | [905005994] |
| 2 | [Daniel Michael Fofanah] | [905006072] |

---

## Project Overview
A desktop application that records farmers, the crops they plant and the harvests they collect in Sierra Leone, in support of the **Feed Salone Strategy** for national food security. It is built in Python with object-oriented programming, stores data in PostgreSQL and uses PyQt6 for the interface:
1. **Models (`models/`):** `Farmer`, `CooperativeFarmer`, abstract `Crop` with crop subclasses (`RiceCrop`, `CassavaCrop`, etc.) and `Harvest`, applying encapsulation, inheritance, polymorphism, abstract classes and composition.
2. **Database (`database.py`):** PostgreSQL layer using `psycopg2` with three linked tables (`farmers`, `crops`, `harvests`) and parameterised queries.
3. **Desktop GUI (`gui/`):** PyQt6 window with a Dashboard, an Add Farmer form and a Harvests table with search, district filter and Add, Update and Delete buttons, styled with `style.qss`.
4. **Web Landing Page (`web/` and `server.py`):** HTML, CSS and JavaScript page served by a small Flask server that reads from the same database.

---

## Repository Contents
* `models/farmer.py` — `Farmer` and `CooperativeFarmer` classes with phone validation.
* `models/crop.py` — Abstract `Crop` class and crop subclasses with yield targets.
* `models/harvest.py` — `Harvest` class linking a farmer and a crop, with income calculation.
* `database.py` — All PostgreSQL functions (create tables, add, get, update, delete).
* `gui/main_windows.py` — PyQt6 main window and dialogs.
* `gui/style.qss` — Qt Style Sheet (green theme).
* `web/index.html`, `web/style.css`, `web/app.js` — Landing page.
* `server.py` — Flask server for the landing page (local use only).
* `test_model.py` — Console test for the model classes.
* `Feed_Salone_Group_Report.docx` — Full project report with design, testing and references.

---

## How to Run in PyCharm

1. **Open the Project Folder:** Open `FEED SALONE 1` in PyCharm.
2. **Install Required Libraries:** Open the PyCharm terminal and run:
   ```bash
   pip install PyQt6 psycopg2-binary flask
   ```
3. **Set Up the Database:** In pgAdmin, create a database named `feed_salone`, then set your password and create the tables:
   ```powershell
   $env:DB_PASSWORD = "your-password"
   python -c "import database; database.create_tables()"
   ```
4. **Run the Desktop App:**
   ```bash
   python gui/main_windows.py
   ```
5. **Run the Web Page (optional):**
   ```bash
   python server.py
   ```
   Then open `http://127.0.0.1:5000` in your browser.
6. **Run the Model Test (optional):**
   ```bash
   python test_model.py
   ```
