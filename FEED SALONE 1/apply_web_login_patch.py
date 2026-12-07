"""Adds the login page and admin Users section to the web page and server.

Before running, make sure these two files are in place:
    web_auth.py      (project root, next to server.py)
    web/login.js     (inside the web folder)

Then run once from the project root:   python apply_web_login_patch.py
Backups are saved as <file>.bak. If any part of a file does not match what
this script expects, NOTHING is changed and it says which part.
"""
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))

CSS = """
/* ---------- Login and user management ---------- */
[hidden] { display: none !important; }
body.locked { overflow: hidden; }
.brand { white-space: nowrap; }
.user-bar { display: flex; align-items: center; gap: 8px; font-size: 0.85rem; color: var(--muted); }
.login-screen {
  position: fixed; inset: 0; z-index: 100; padding: 20px;
  display: flex; align-items: center; justify-content: center;
  background: linear-gradient(135deg, #1E7A34 0%, #2fa24c 100%);
}
.login-card {
  width: 100%; max-width: 380px; padding: 32px 28px; text-align: center;
  background: #ffffff; border-radius: 16px; box-shadow: 0 20px 50px rgba(0, 0, 0, 0.25);
  display: flex; flex-direction: column; gap: 14px;
}
.login-card h1 { color: var(--green); font-size: 1.8rem; }
.login-card .sub { color: var(--muted); }
.login-card label { text-align: left; }
.login-card .check { flex-direction: row; align-items: center; gap: 8px; font-weight: 400; }
.form-error { color: var(--red); min-height: 1.3em; font-size: 0.9rem; text-align: left; }
.wide-btn { width: 100%; padding: 11px 24px; }
dialog { margin: auto; border: none; border-radius: 14px; padding: 24px; width: 92%; max-width: 400px; box-shadow: 0 20px 50px rgba(0, 0, 0, 0.3); }
dialog::backdrop { background: rgba(0, 0, 0, 0.45); }
.dialog-form { display: flex; flex-direction: column; gap: 12px; }
.dialog-form h3 { color: var(--green); }
/* Viewers can read but not change anything */
body.readonly #farmer-form,
body.readonly #harvest-form,
body.readonly .col-actions,
body.readonly .row-actions,
body.readonly .card-actions { display: none !important; }
"""

NAV_OLD = ('      <a href="#harvests">Harvests</a>\n'
           '      <span id="live" class="live off">○ Connecting...</span>\n')
NAV_NEW = ('      <a href="#harvests">Harvests</a>\n'
           '      <a href="#users" id="nav-users" hidden>Users</a>\n'
           '      <span id="live" class="live off">○ Connecting...</span>\n'
           '      <span id="user-bar" class="user-bar" hidden>\n'
           '        <span id="whoami"></span>\n'
           '        <button class="btn-small" id="change-pw-btn" type="button">Change password</button>\n'
           '        <button class="btn-small" id="logout-btn" type="button">Log out</button>\n'
           '      </span>\n')

TOAST_OLD = '  <div id="toast" class="toast" role="status" aria-live="polite"></div>\n'
TOAST_NEW = '''  <section id="users" class="section alt" hidden>
    <h2>Users</h2>

    <form id="user-form" class="panel">
      <h3>Add a user</h3>
      <div class="form-grid">
        <label>Username <input id="u-username" required minlength="3" maxlength="30" autocomplete="off"></label>
        <label>Full name <input id="u-fullname" required maxlength="100" autocomplete="off"></label>
        <label>Role <select id="u-role"></select></label>
        <label>Temporary password <input id="u-password" type="password" required minlength="8" autocomplete="new-password"></label>
      </div>
      <p class="muted">The new user must choose their own password at first login.
        Roles: admin = everything, officer = add and edit records, viewer = read-only.</p>
      <div class="form-actions">
        <button class="btn-solid" type="submit">Create User</button>
      </div>
    </form>

    <div class="table-wrap">
      <table>
        <thead>
          <tr><th>Username</th><th>Full name</th><th>Role</th><th>Active</th><th>Created</th><th>Actions</th></tr>
        </thead>
        <tbody id="user-body"></tbody>
      </table>
    </div>
  </section>

''' + TOAST_OLD + '''
  <div id="login-screen" class="login-screen">
    <form id="login-form" class="login-card">
      <h1>Feed Salone</h1>
      <p class="sub">Crop Yield System &middot; please sign in</p>
      <label>Username <input id="login-username" type="text" autocomplete="username" required></label>
      <label>Password <input id="login-password" type="password" autocomplete="current-password" required></label>
      <label class="check"><input id="login-show" type="checkbox"> Show password</label>
      <p id="login-error" class="form-error" role="alert"></p>
      <button class="btn-solid wide-btn" type="submit">Log In</button>
    </form>
  </div>

  <dialog id="pw-dialog">
    <form id="pw-form" class="dialog-form">
      <h3>Change password</h3>
      <p id="pw-note" class="muted" hidden>You must choose a new password before continuing.</p>
      <label>Current password <input id="pw-old" type="password" autocomplete="current-password" required></label>
      <label>New password <input id="pw-new" type="password" autocomplete="new-password" required minlength="8"></label>
      <label>Confirm new password <input id="pw-confirm" type="password" autocomplete="new-password" required></label>
      <p id="pw-error" class="form-error" role="alert"></p>
      <div class="form-actions">
        <button class="btn-solid" type="submit">Save</button>
        <button class="btn-light" id="pw-cancel" type="button">Cancel</button>
      </div>
    </form>
  </dialog>
'''

# file -> list of (old, new) edits. "APPEND" adds text to the end of the file.
PLAN = {
    "server.py": [
        ("import database\nfrom models.farmer import Farmer\n",
         "import database\nimport web_auth\nfrom models.farmer import Farmer\n"),
        ('app = Flask(__name__, static_folder=WEB_DIR, static_url_path="")\n',
         'app = Flask(__name__, static_folder=WEB_DIR, static_url_path="")\n'
         'web_auth.install(app)  # login, roles and the admin API\n'),
    ],
    "web/index.html": [
        ("<body>\n", '<body class="locked">\n'),
        (NAV_OLD, NAV_NEW),
        ("<th>Actions</th>", '<th class="col-actions">Actions</th>'),
        (TOAST_OLD, TOAST_NEW),
        ('  <script src="app.js"></script>\n',
         '  <script src="app.js"></script>\n  <script src="login.js"></script>\n'),
    ],
    "web/app.js": [
        ('  if (!response.ok) throw new Error(data.error || "Request failed.");\n',
         '  if (response.status === 401 && path !== "/login") showLogin();\n'
         '  if (response.status === 403 && data.must_change) showPasswordDialog(true);\n'
         '  if (!response.ok) throw new Error(data.error || "Request failed.");\n'),
        ('  } catch (error) {\n    setLive(false, "start the server with: python server.py");\n',
         '  } catch (error) {\n    if (!state.user) return;   // logged out: the login screen is showing\n'
         '    setLive(false, "start the server with: python server.py");\n'),
        ("refresh();\nsetInterval(() => { if (!document.hidden) refresh(); }, REFRESH_MS);\n",
         "// refresh() now starts from login.js once the user is logged in\n"
         "setInterval(() => { if (state.user && !document.hidden) refresh(); }, REFRESH_MS);\n"),
    ],
    "web/style.css": [("APPEND", CSS)],
}


def read(path):
    with open(path, "r", encoding="utf-8", newline="") as f:
        raw = f.read()
    return raw, "\r\n" in raw, raw.replace("\r\n", "\n")


def main():
    for needed in ("web_auth.py", os.path.join("web", "login.js")):
        if not os.path.exists(os.path.join(ROOT, needed)):
            print(f"Missing file: {needed}. Copy it into place first.")
            sys.exit(1)

    results = {}
    for name, edits in PLAN.items():
        path = os.path.join(ROOT, *name.split("/"))
        if not os.path.exists(path):
            print(f"Cannot find {name}.")
            sys.exit(1)
        raw, crlf, text = read(path)
        if ("login.js" in text or "web_auth" in text
                or "Login and user management" in text):
            print(f"{name} already has the login feature. Nothing to do.")
            sys.exit(0)
        for number, (old, new) in enumerate(edits, start=1):
            if old == "APPEND":
                text = text.rstrip("\n") + "\n" + new
                continue
            found = text.count(old)
            if found != 1:
                print(f"{name}: edit {number} not applied (expected 1 match, "
                      f"found {found}). Nothing was changed.")
                print("Looking for:\n" + old)
                sys.exit(1)
            text = text.replace(old, new)
        results[path] = (raw, crlf, text)

    for path, (raw, crlf, text) in results.items():
        with open(path + ".bak", "w", encoding="utf-8", newline="") as f:
            f.write(raw)
        with open(path, "w", encoding="utf-8", newline="\r\n" if crlf else "\n") as f:
            f.write(text)
        print("Updated", os.path.relpath(path, ROOT))
    print("Done. Backups were saved as <file>.bak")


if __name__ == "__main__":
    main()
