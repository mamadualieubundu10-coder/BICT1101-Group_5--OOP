"use strict";

// Login, password change and user management for the Feed Salone web page.
// Loaded AFTER app.js, so it can use $, el, button, api, toast, state and refresh().

const ROLES = ["admin", "officer", "viewer"];
state.user = null;
state.users = [];
let passwordForced = false;

const canEdit = () => !!state.user && state.user.role !== "viewer";
const isAdmin = () => !!state.user && state.user.role === "admin";
const friendly = (error) =>
  error instanceof TypeError ? "Cannot reach the server. Run python server.py." : error.message;

// ---------- login screen ----------
function showLogin() {
  const expired = !!state.user;      // we were logged in, so the session ended
  state.user = null;
  state.farmers = []; state.crops = []; state.harvests = []; state.users = [];
  $("farmer-cards").replaceChildren();
  $("harvest-body").replaceChildren();
  $("user-body").replaceChildren();
  $("pw-dialog").close();
  document.body.classList.add("locked");
  $("login-screen").hidden = false;
  $("user-bar").hidden = true;
  $("nav-users").hidden = true;
  $("users").hidden = true;
  $("login-form").reset();
  $("login-password").type = "password";
  $("login-error").textContent = expired ? "Your session ended. Please log in again." : "";
  $("login-username").focus();
}

function onLoggedIn(user) {
  state.user = user;
  $("login-screen").hidden = true;
  document.body.classList.remove("locked");
  document.body.classList.toggle("readonly", !canEdit());
  $("whoami").textContent = `${user.full_name} (${user.role})`;
  $("user-bar").hidden = false;
  $("nav-users").hidden = !isAdmin();
  $("users").hidden = !isAdmin();
  resetFarmerForm();
  resetHarvestForm();
  if (user.must_change) showPasswordDialog(true);
  else refresh();
  if (isAdmin() && !user.must_change) loadUsers();
}

$("login-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  $("login-error").textContent = "";
  try {
    const user = await api("/login", {
      method: "POST",
      body: JSON.stringify({
        username: $("login-username").value.trim(),
        password: $("login-password").value,
      }),
    });
    onLoggedIn(user);
  } catch (error) {
    $("login-error").textContent = friendly(error);
    $("login-password").value = "";
    $("login-password").focus();
  }
});

$("login-show").addEventListener("change", (event) => {
  $("login-password").type = event.target.checked ? "text" : "password";
});

$("logout-btn").addEventListener("click", async () => {
  try { await api("/logout", { method: "POST", body: "{}" }); } catch (error) { /* ignore */ }
  state.user = null;                 // a deliberate logout is not an "expired session"
  showLogin();
});

// ---------- change password ----------
function showPasswordDialog(forced = false) {
  passwordForced = forced;
  $("pw-form").reset();
  $("pw-error").textContent = "";
  $("pw-note").hidden = !forced;
  $("pw-cancel").hidden = forced;
  if (!$("pw-dialog").open) $("pw-dialog").showModal();
}

$("change-pw-btn").addEventListener("click", () => showPasswordDialog(false));
$("pw-cancel").addEventListener("click", () => $("pw-dialog").close());
// While a password change is required, Escape must not close the window.
$("pw-dialog").addEventListener("cancel", (event) => {
  if (passwordForced) event.preventDefault();
});

$("pw-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  if ($("pw-new").value !== $("pw-confirm").value) {
    $("pw-error").textContent = "The new passwords do not match.";
    return;
  }
  try {
    await api("/change-password", {
      method: "POST",
      body: JSON.stringify({ old_password: $("pw-old").value, new_password: $("pw-new").value }),
    });
    state.user.must_change = false;
    passwordForced = false;
    $("pw-dialog").close();
    toast("Password changed.");
    refresh();
    if (isAdmin()) loadUsers();
  } catch (error) {
    $("pw-error").textContent = friendly(error);
  }
});

// ---------- admin: users ----------
async function loadUsers() {
  try {
    state.users = await api("/users");
    renderUsers();
  } catch (error) { toast(error.message, true); }
}

function renderUsers() {
  const body = $("user-body");
  body.replaceChildren();
  for (const u of state.users) {
    const isSelf = u.id === state.user.id;
    const tr = el("tr");
    tr.append(el("td", "", u.username), el("td", "", u.full_name));

    const roleCell = el("td");
    const roleSelect = el("select");
    fillSelect(roleSelect, ROLES);
    roleSelect.value = u.role;
    roleSelect.disabled = isSelf;
    roleSelect.addEventListener("change", () => updateUser(u, { role: roleSelect.value }));
    roleCell.append(roleSelect);
    tr.append(roleCell, el("td", "", u.is_active ? "Yes" : "No"), el("td", "", u.created_at));

    const actions = el("td", "row-actions");
    if (isSelf) {
      actions.append(el("span", "muted", "(you)"));
    } else {
      actions.append(
        button("Reset password", "btn-small", () => resetUserPassword(u)),
        button(u.is_active ? "Disable" : "Enable", "btn-small", () => updateUser(u, { is_active: !u.is_active })),
        button("Delete", "btn-small danger", () => deleteUser(u)));
    }
    tr.append(actions);
    body.append(tr);
  }
}

async function updateUser(u, changes) {
  try {
    await api(`/users/${u.id}`, { method: "PUT", body: JSON.stringify(changes) });
    toast("User updated.");
  } catch (error) { toast(error.message, true); }
  loadUsers();
}

async function resetUserPassword(u) {
  const password = prompt(`New password for ${u.username}\n(at least 8 characters, with a letter and a number):`);
  if (!password) return;
  try {
    await api(`/users/${u.id}/reset-password`, { method: "POST", body: JSON.stringify({ password }) });
    toast("Password reset.");
  } catch (error) { toast(error.message, true); }
}

async function deleteUser(u) {
  if (!confirm(`Delete ${u.username}? This cannot be undone.`)) return;
  try {
    await api(`/users/${u.id}`, { method: "DELETE" });
    toast("User deleted.");
  } catch (error) { toast(error.message, true); }
  loadUsers();
}

$("user-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  try {
    await api("/users", {
      method: "POST",
      body: JSON.stringify({
        username: $("u-username").value.trim(),
        full_name: $("u-fullname").value.trim(),
        role: $("u-role").value,
        password: $("u-password").value,
      }),
    });
    toast("User created.");
    $("user-form").reset();
    $("u-role").value = "officer";
    loadUsers();
  } catch (error) { toast(error.message, true); }
});

// ---------- start ----------
fillSelect($("u-role"), ROLES);
$("u-role").value = "officer";

(async function startAuth() {
  try { onLoggedIn(await api("/me")); }
  catch (error) { showLogin(); }
})();
