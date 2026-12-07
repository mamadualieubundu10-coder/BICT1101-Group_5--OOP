"""Login and admin API for the Feed Salone web server (Flask).

It reuses auth.py, so the web page and the PyQt6 app share the same users,
passwords and roles (admin, officer, viewer).

Added to server.py with two lines:
    import web_auth
    web_auth.install(app)

What install() does
  * every /api/ route needs a login (except /api/login)
  * viewers may only read; officers and admins may add, edit and delete
  * only admins may use /api/users
  * a user who must change their password can do nothing else until they do
  * 5 wrong passwords lock that username and address for 5 minutes
"""
import os
import secrets
import time
from datetime import timedelta

from flask import g, jsonify, request, session

import auth

MAX_FAILS = 5
LOCK_SECONDS = 300
SAFE_METHODS = ("GET", "HEAD", "OPTIONS")
ALWAYS_ALLOWED = ("/api/me", "/api/change-password", "/api/logout")

_fails = {}  # (ip, username) -> (count, time of first failure)


# ----------------------------- helpers -----------------------------
def _error(message, code=400, **extra):
    body = {"error": message}
    body.update(extra)
    return jsonify(body), code


def _json():
    return request.get_json(silent=True) or {}


def _public(user):
    """The user fields that are safe to send to the browser."""
    return {
        "id": user["id"],
        "username": user["username"],
        "full_name": user["full_name"],
        "role": user["role"],
        "is_active": user["is_active"],
        "must_change": user.get("must_change", False),
        "created_at": str(user["created_at"])[:16],
    }


def current_user():
    """The logged-in user (read fresh from the database), or None.

    Reading it on every request means a disabled account or a changed role
    takes effect straight away.
    """
    if "user" not in g:
        g.user = None
        user_id = session.get("uid")
        if user_id is not None:
            row = auth.get_user_by_id(user_id)
            if row and row["is_active"]:
                g.user = {k: v for k, v in row.items() if k != "password_hash"}
    return g.user


def _locked(key):
    entry = _fails.get(key)
    if not entry:
        return False
    count, since = entry
    if time.time() - since > LOCK_SECONDS:
        _fails.pop(key, None)
        return False
    return count >= MAX_FAILS


def _record_fail(key):
    count, since = _fails.get(key, (0, time.time()))
    _fails[key] = (count + 1, since)


# ------------------------------ install ------------------------------
def install(app):
    key = os.getenv("FS_SECRET_KEY")
    if not key:
        key = secrets.token_hex(32)
        print("[AUTH] FS_SECRET_KEY is not set: web logins end when the "
              "server restarts.")
    app.secret_key = key
    app.config.update(
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
    )

    auth.create_users_table()
    auth.ensure_default_admin()

    # ----------------------- the gatekeeper -----------------------
    @app.before_request
    def guard():
        path = request.path
        if not path.startswith("/api/"):
            return None  # the HTML, CSS and JS files are public
        # A web form on another site cannot send JSON, so this blocks CSRF.
        if (request.method not in SAFE_METHODS
                and request.mimetype != "application/json"):
            return _error("Requests must be sent as JSON.", 415)
        if path == "/api/login":
            return None

        user = current_user()
        if user is None:
            return _error("Please log in.", 401)
        if user["must_change"] and path not in ALWAYS_ALLOWED:
            return _error("You must change your password first.", 403,
                          must_change=True)
        if path.startswith("/api/users"):
            if not auth.is_admin(user):
                return _error("Administrators only.", 403)
        elif (request.method not in SAFE_METHODS
              and path not in ALWAYS_ALLOWED and not auth.can_edit(user)):
            return _error("Your role is read-only.", 403)
        return None

    # ----------------------- login and account -----------------------
    @app.post("/api/login")
    def login():
        data = _json()
        username = str(data.get("username", "")).strip().lower()
        password = str(data.get("password", ""))
        key = (request.remote_addr, username)
        if _locked(key):
            return _error("Too many failed attempts. Try again in a few "
                          "minutes.", 429)
        user, message = auth.authenticate(username, password)
        if user is None:
            if message.startswith("Cannot reach"):
                return _error(message, 503)
            _record_fail(key)
            return _error(message, 401)
        _fails.pop(key, None)
        session.clear()
        session["uid"] = user["id"]
        session.permanent = True
        return jsonify(_public(user))

    @app.post("/api/logout")
    def logout():
        session.clear()
        return jsonify({"ok": True})

    @app.get("/api/me")
    def me():
        return jsonify(_public(current_user()))

    @app.post("/api/change-password")
    def change_password():
        data = _json()
        ok, message = auth.change_password(
            current_user()["id"], str(data.get("old_password", "")),
            str(data.get("new_password", "")))
        if not ok:
            return _error(message)
        return jsonify({"ok": True})

    # ----------------------- admin: users -----------------------
    def not_self(user_id):
        """Admins change their own password from the account buttons."""
        if user_id == current_user()["id"]:
            return _error("You cannot do this to your own account here.")
        return None

    @app.get("/api/users")
    def users_list():
        return jsonify([_public(u) for u in auth.list_users()])

    @app.post("/api/users")
    def users_create():
        data = _json()
        ok, message = auth.create_user(
            data.get("username", ""), data.get("full_name", ""),
            str(data.get("password", "")), data.get("role", ""),
            must_change=True)
        if not ok:
            return _error(message)
        return jsonify({"ok": True}), 201

    @app.put("/api/users/<int:user_id>")
    def users_update(user_id):
        blocked = not_self(user_id)
        if blocked:
            return blocked
        data = _json()
        if "role" in data:
            ok, message = auth.set_role(user_id, data["role"])
            if not ok:
                return _error(message)
        if "is_active" in data:
            if not isinstance(data["is_active"], bool):
                return _error("is_active must be true or false.")
            ok, message = auth.set_active(user_id, data["is_active"])
            if not ok:
                return _error(message)
        return jsonify({"ok": True})

    @app.post("/api/users/<int:user_id>/reset-password")
    def users_reset(user_id):
        blocked = not_self(user_id)
        if blocked:
            return blocked
        ok, message = auth.reset_password(
            user_id, str(_json().get("password", "")))
        if not ok:
            return _error(message)
        return jsonify({"ok": True})

    @app.delete("/api/users/<int:user_id>")
    def users_delete(user_id):
        blocked = not_self(user_id)
        if blocked:
            return blocked
        ok, message = auth.delete_user(user_id)
        if not ok:
            return _error(message)
        return jsonify({"ok": True})
