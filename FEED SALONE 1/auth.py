
"""Login and user management for the Feed Salone Crop Yield System.

Passwords are never stored as plain text. Each one is salted and hashed with
PBKDF2-HMAC-SHA256 (Python standard library) and only the hash is saved.

Roles
    admin    - everything, plus the Users tab
    officer  - add farmers; add, update and delete harvests
    viewer   - read-only (dashboard and harvest table)
"""
import hashlib
import hmac
import os
import re
import secrets

import database

ROLES = ("admin", "officer", "viewer")
ITERATIONS = 200_000
MIN_PASSWORD_LENGTH = 8

# False: users log straight in, with no forced "change your password" step.
# True:  new users and users whose password an admin reset must choose a new
#        password at their next login.
# Anyone can still change their own password later from the Account menu
# (desktop) or the "Change password" button (web page).
FORCE_PASSWORD_CHANGE = False

# Created automatically the first time the app runs with an empty users table.
# Change this password from the Account menu after your first login.
DEFAULT_ADMIN_USERNAME = "admin"
DEFAULT_ADMIN_PASSWORD = os.getenv("FS_ADMIN_PASSWORD", "Admin@123")


# ----------------------------- passwords -----------------------------
def hash_password(password):
    """Return 'pbkdf2_sha256$iterations$salt$hash' for the given password."""
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), bytes.fromhex(salt), ITERATIONS)
    return f"pbkdf2_sha256${ITERATIONS}${salt}${digest.hex()}"


def verify_password(password, stored):
    """True if the password matches the stored hash."""
    try:
        _algorithm, iterations, salt, expected = stored.split("$")
        digest = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"),
            bytes.fromhex(salt), int(iterations))
    except (ValueError, AttributeError):
        return False
    return hmac.compare_digest(digest.hex(), expected)


def password_problem(password):
    """Return a message if the password is too weak, otherwise None."""
    if len(password) < MIN_PASSWORD_LENGTH:
        return f"Password must be at least {MIN_PASSWORD_LENGTH} characters."
    if not re.search(r"[A-Za-z]", password) or not re.search(r"\d", password):
        return "Password must contain at least one letter and one number."
    return None


# ------------------------------ helpers ------------------------------
def _clean(username):
    return (username or "").strip().lower()


def _apply_policy(row):
    """Ignore the stored 'must change password' flag unless it is switched on."""
    if row is not None and not FORCE_PASSWORD_CHANGE:
        row["must_change"] = False
    return row


def _public(row):
    """A user dictionary without the password hash."""
    return {key: value for key, value in row.items() if key != "password_hash"}


def create_users_table():
    """Create the users table if it does not exist. Returns True on success."""
    return database._execute(
        """CREATE TABLE IF NOT EXISTS users (
               id SERIAL PRIMARY KEY,
               username VARCHAR(30) NOT NULL UNIQUE,
               full_name VARCHAR(100) NOT NULL,
               password_hash TEXT NOT NULL,
               role VARCHAR(10) NOT NULL DEFAULT 'viewer'
                   CHECK (role IN ('admin', 'officer', 'viewer')),
               is_active BOOLEAN NOT NULL DEFAULT TRUE,
               must_change BOOLEAN NOT NULL DEFAULT FALSE,
               created_at TIMESTAMP NOT NULL DEFAULT NOW())""") is not None


def get_user_by_id(user_id):
    rows = database._execute(
        "SELECT * FROM users WHERE id = %s", (user_id,), fetch=True)
    return _apply_policy(rows[0]) if rows else None


def count_users():
    rows = database._execute("SELECT COUNT(*) AS n FROM users", fetch=True)
    return rows[0]["n"] if rows else 0


def count_active_admins():
    rows = database._execute(
        "SELECT COUNT(*) AS n FROM users "
        "WHERE role = 'admin' AND is_active", fetch=True)
    return rows[0]["n"] if rows else 0


def _is_last_admin(user):
    """True if this user is the only active administrator left."""
    return (user["role"] == "admin" and user["is_active"]
            and count_active_admins() <= 1)


# ------------------------------- login -------------------------------
def authenticate(username, password):
    """Check a login. Returns (user_dict, None) or (None, error_message)."""
    rows = database._execute(
        "SELECT * FROM users WHERE username = %s",
        (_clean(username),), fetch=True)
    if rows is None:
        return None, "Cannot reach the database."
    if not rows:
        hash_password(password)  # keeps the timing similar for unknown users
        return None, "Wrong username or password."
    row = _apply_policy(rows[0])
    if not verify_password(password, row["password_hash"]):
        return None, "Wrong username or password."
    if not row["is_active"]:
        return None, "This account is disabled. Ask an administrator."
    return _public(row), None


def change_password(user_id, old_password, new_password):
    """The user changes their own password. Returns (ok, message)."""
    user = get_user_by_id(user_id)
    if user is None or not verify_password(old_password, user["password_hash"]):
        return False, "The current password is not correct."
    problem = password_problem(new_password)
    if problem:
        return False, problem
    if verify_password(new_password, user["password_hash"]):
        return False, "Choose a password different from the current one."
    done = database._execute(
        "UPDATE users SET password_hash = %s, must_change = FALSE "
        "WHERE id = %s", (hash_password(new_password), user_id))
    return (True, "Password changed.") if done else (False, "Update failed.")


# --------------------------- user management ---------------------------
def list_users():
    return database._execute(
        "SELECT id, username, full_name, role, is_active, created_at "
        "FROM users ORDER BY id", fetch=True) or []


def create_user(username, full_name, password, role, must_change=False):
    """Add a user. Returns (ok, message)."""
    username = _clean(username)
    full_name = (full_name or "").strip()
    if not re.fullmatch(r"[a-z0-9_.]{3,30}", username):
        return False, ("Username must be 3 to 30 characters: letters, "
                       "numbers, dot or underscore.")
    if not full_name:
        return False, "Full name is required."
    if role not in ROLES:
        return False, "Role must be admin, officer or viewer."
    problem = password_problem(password)
    if problem:
        return False, problem
    existing = database._execute(
        "SELECT 1 FROM users WHERE username = %s", (username,), fetch=True)
    if existing:
        return False, "That username is already taken."
    done = database._execute(
        "INSERT INTO users (username, full_name, password_hash, role, "
        "must_change) VALUES (%s, %s, %s, %s, %s)",
        (username, full_name, hash_password(password), role, must_change))
    return (True, "User created.") if done else (False, "Could not save the user.")


def set_role(user_id, role):
    user = get_user_by_id(user_id)
    if user is None:
        return False, "User not found."
    if role not in ROLES:
        return False, "Role must be admin, officer or viewer."
    if role != "admin" and _is_last_admin(user):
        return False, "You cannot remove the last active administrator."
    done = database._execute(
        "UPDATE users SET role = %s WHERE id = %s", (role, user_id))
    return (True, "Role updated.") if done else (False, "Update failed.")


def set_active(user_id, active):
    user = get_user_by_id(user_id)
    if user is None:
        return False, "User not found."
    if not active and _is_last_admin(user):
        return False, "You cannot disable the last active administrator."
    done = database._execute(
        "UPDATE users SET is_active = %s WHERE id = %s", (active, user_id))
    return (True, "Account updated.") if done else (False, "Update failed.")


def reset_password(user_id, new_password):
    """An admin sets a new password for a user."""
    problem = password_problem(new_password)
    if problem:
        return False, problem
    done = database._execute(
        "UPDATE users SET password_hash = %s, must_change = TRUE "
        "WHERE id = %s", (hash_password(new_password), user_id))
    if not done:
        return False, "Update failed."
    if FORCE_PASSWORD_CHANGE:
        return True, "Password reset. The user must change it at next login."
    return True, "Password reset."


def delete_user(user_id):
    user = get_user_by_id(user_id)
    if user is None:
        return False, "User not found."
    if _is_last_admin(user):
        return False, "You cannot delete the last active administrator."
    done = database._execute("DELETE FROM users WHERE id = %s", (user_id,))
    return (True, "User deleted.") if done else (False, "Delete failed.")


def ensure_default_admin():
    """Create the first administrator if there are no users yet."""
    if count_users() == 0:
        ok, _message = create_user(
            DEFAULT_ADMIN_USERNAME, "System Administrator",
            DEFAULT_ADMIN_PASSWORD, "admin", must_change=True)
        if ok:
            print(f"[AUTH] First run: created user '{DEFAULT_ADMIN_USERNAME}'. "
                  "Change its password from the Account menu.")


# ------------------------------ permissions ------------------------------
def can_edit(user):
    """Admins and officers may add, update and delete records."""
    return user["role"] in ("admin", "officer")


def is_admin(user):
    return user["role"] == "admin"
