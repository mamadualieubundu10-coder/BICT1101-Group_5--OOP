"use strict";

// Keep these lists in step with gui/main_window.py
const CROPS = ["Rice", "Cassava", "Groundnut", "Sweet Potato", "Onion", "Pepper", "Okra"];
const DISTRICTS = ["Freetown", "Bo", "Kenema", "Makeni", "Kono"];
const REFRESH_MS = 5000; // the page asks the server for fresh data every 5 seconds

const $ = (id) => document.getElementById(id);
const state = { farmers: [], crops: [], harvests: [], editFarmerId: null, editHarvestId: null };

// ---------- small helpers ----------
function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text; // textContent keeps user text safe
  return node;
}

function button(label, className, onClick) {
  const b = el("button", className, label);
  b.type = "button";
  b.addEventListener("click", onClick);
  return b;
}

async function api(path, options = {}) {
  const response = await fetch("/api" + path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const data = await response.json().catch(() => ({}));
  if (response.status === 401 && path !== "/login") showLogin();
  if (response.status === 403 && data.must_change) showPasswordDialog(true);
  if (!response.ok) throw new Error(data.error || "Request failed.");
  return data;
}

let toastTimer;
function toast(message, isError = false) {
  const box = $("toast");
  box.textContent = message;
  box.className = "toast show" + (isError ? " error" : "");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { box.className = "toast"; }, 4000);
}

const today = () => new Date().toLocaleDateString("en-CA"); // YYYY-MM-DD
const fmtKg = (n) => Number(n).toLocaleString(undefined, { maximumFractionDigits: 2 });
const initials = (name) =>
  name.split(/\s+/).filter(Boolean).slice(0, 2).map((w) => w[0].toUpperCase()).join("");

function fillSelect(select, items) {
  select.replaceChildren(...items.map((item) => {
    const option = document.createElement("option");
    option.value = item.value !== undefined ? item.value : item;
    option.textContent = item.label !== undefined ? item.label : item;
    return option;
  }));
}

function setLive(ok, message) {
  const badge = $("live");
  badge.className = "live " + (ok ? "on" : "off");
  badge.textContent = ok
    ? "● Live · updated " + new Date().toLocaleTimeString()
    : "○ Offline · " + message;
}

// ---------- loading data ----------
async function refresh() {
  try {
    const [stats, farmers, crops, harvests] = await Promise.all([
      api("/stats"), api("/farmers"), api("/crops"), api("/harvests"),
    ]);
    state.farmers = farmers;
    state.crops = crops;
    state.harvests = harvests;
    renderStats(stats);
    renderFarmers();
    renderCropChoices();
    renderHarvests();
    setLive(true);
  } catch (error) {
    if (!state.user) return;   // logged out: the login screen is showing
    setLive(false, "start the server with: python server.py");
    if (!state.farmers.length) {
      $("farmer-cards").replaceChildren(
        el("p", "empty", "Cannot reach the server. Run python server.py and open http://127.0.0.1:5000"));
    }
  }
}

// ---------- rendering ----------
function renderStats(s) {
  $("stat-farmers").textContent = s.farmers;
  $("stat-districts").textContent = s.districts;
  $("stat-kg").textContent = fmtKg(s.total_kg);
  $("stat-crops").textContent = s.crop_types;
}

function renderFarmers() {
  const box = $("farmer-cards");
  box.replaceChildren();
  if (!state.farmers.length) {
    box.append(el("p", "empty", "No farmers yet. Add one above."));
    return;
  }
  for (const f of state.farmers) {
    const card = el("article", "farmer");
    const crops = el("p");
    if (f.crops) f.crops.split(", ").forEach((c) => crops.append(el("span", "tag", c)));
    else crops.append(el("span", "muted", "No crop yet"));
    const actions = el("div", "card-actions");
    actions.append(
      button("Edit", "btn-small", () => startEditFarmer(f)),
      button("Delete", "btn-small danger", () => deleteFarmer(f)));
    card.append(
      el("div", "avatar", initials(f.name)),
      el("h3", "", f.name),
      el("p", "district", f.district),
      crops,
      el("p", "meta", fmtKg(f.total_kg) + " kg harvested"),
      el("p", "meta", f.phone),
      actions);
    box.append(card);
  }
}

function renderCropChoices() {
  const select = $("h-crop");
  const keep = select.value;
  fillSelect(select, state.crops.map((c) => ({
    value: c.id, label: `${c.farmer} - ${c.crop_type} (${c.district})`,
  })));
  if (keep) select.value = keep;
}

function renderHarvests() {
  const query = $("h-search").value.trim().toLowerCase();
  const district = $("h-district").value;
  const rows = state.harvests.filter((h) =>
    (district === "All Districts" || h.district === district) &&
    (!query || `${h.farmer} ${h.crop_type} ${h.harvest_date}`.toLowerCase().includes(query)));

  const body = $("harvest-body");
  body.replaceChildren();
  if (!rows.length) {
    const tr = el("tr");
    const td = el("td", "empty", "No harvest records to show.");
    td.colSpan = 6;
    tr.append(td);
    body.append(tr);
    return;
  }
  for (const h of rows) {
    const tr = el("tr");
    [h.farmer, h.district, h.crop_type, fmtKg(h.yield_kg), h.harvest_date]
      .forEach((text) => tr.append(el("td", "", text)));
    const actions = el("td", "row-actions");
    actions.append(
      button("Edit", "btn-small", () => startEditHarvest(h)),
      button("Delete", "btn-small danger", () => deleteHarvest(h)));
    tr.append(actions);
    body.append(tr);
  }
}

// ---------- farmer form ----------
function resetFarmerForm() {
  $("farmer-form").reset();
  state.editFarmerId = null;
  $("f-crop").disabled = false;
  $("f-planting").disabled = false;
  $("f-planting").value = today();
  $("farmer-form-title").textContent = "Register a farmer";
  $("farmer-submit").textContent = "Save Farmer";
  $("farmer-cancel").hidden = true;
}

function startEditFarmer(f) {
  state.editFarmerId = f.id;
  $("f-name").value = f.name;
  $("f-district").value = f.district;
  $("f-phone").value = f.phone;
  $("f-crop").disabled = true;      // crop is not changed when editing a farmer
  $("f-planting").disabled = true;
  $("farmer-form-title").textContent = "Edit farmer";
  $("farmer-submit").textContent = "Update Farmer";
  $("farmer-cancel").hidden = false;
  $("farmer-form").scrollIntoView({ behavior: "smooth", block: "center" });
}

async function deleteFarmer(f) {
  if (!confirm(`Delete ${f.name}? Their crops and harvests will be deleted too.`)) return;
  try {
    await api(`/farmers/${f.id}`, { method: "DELETE" });
    toast("Farmer deleted.");
    if (state.editFarmerId === f.id) resetFarmerForm();
    await refresh();
  } catch (error) { toast(error.message, true); }
}

$("farmer-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const body = {
    name: $("f-name").value.trim(),
    district: $("f-district").value,
    phone: $("f-phone").value.trim(),
  };
  try {
    if (state.editFarmerId) {
      await api(`/farmers/${state.editFarmerId}`, { method: "PUT", body: JSON.stringify(body) });
      toast("Farmer updated.");
    } else {
      body.crop = $("f-crop").value;
      body.planting_date = $("f-planting").value;
      await api("/farmers", { method: "POST", body: JSON.stringify(body) });
      toast("Farmer registered.");
    }
    resetFarmerForm();
    await refresh();
  } catch (error) { toast(error.message, true); }
});
$("farmer-cancel").addEventListener("click", resetFarmerForm);

// ---------- harvest form ----------
function resetHarvestForm() {
  $("harvest-form").reset();
  state.editHarvestId = null;
  $("h-crop").disabled = false;
  $("h-date").value = today();
  $("harvest-form-title").textContent = "Record a harvest";
  $("harvest-submit").textContent = "Save Harvest";
  $("harvest-cancel").hidden = true;
}

function startEditHarvest(h) {
  state.editHarvestId = h.id;
  $("h-crop").value = h.crop_id;
  $("h-crop").disabled = true;      // crop cannot change; only yield and date
  $("h-yield").value = h.yield_kg;
  $("h-date").value = h.harvest_date;
  $("harvest-form-title").textContent = "Edit harvest";
  $("harvest-submit").textContent = "Update Harvest";
  $("harvest-cancel").hidden = false;
  $("harvest-form").scrollIntoView({ behavior: "smooth", block: "center" });
}

async function deleteHarvest(h) {
  if (!confirm(`Delete the harvest of ${h.farmer} (${h.crop_type}, ${h.harvest_date})?`)) return;
  try {
    await api(`/harvests/${h.id}`, { method: "DELETE" });
    toast("Harvest deleted.");
    if (state.editHarvestId === h.id) resetHarvestForm();
    await refresh();
  } catch (error) { toast(error.message, true); }
}

$("harvest-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const common = { yield_kg: Number($("h-yield").value), harvest_date: $("h-date").value };
  try {
    if (state.editHarvestId) {
      await api(`/harvests/${state.editHarvestId}`, { method: "PUT", body: JSON.stringify(common) });
      toast("Harvest updated.");
    } else {
      await api("/harvests", {
        method: "POST",
        body: JSON.stringify({ ...common, crop_id: Number($("h-crop").value) }),
      });
      toast("Harvest saved.");
    }
    resetHarvestForm();
    await refresh();
  } catch (error) { toast(error.message, true); }
});
$("harvest-cancel").addEventListener("click", resetHarvestForm);
$("h-search").addEventListener("input", renderHarvests);
$("h-district").addEventListener("change", renderHarvests);

// ---------- start ----------
fillSelect($("f-district"), DISTRICTS);
fillSelect($("f-crop"), CROPS);
fillSelect($("h-district"), ["All Districts", ...DISTRICTS]);
resetFarmerForm();
resetHarvestForm();
// refresh() now starts from login.js once the user is logged in
setInterval(() => { if (state.user && !document.hidden) refresh(); }, REFRESH_MS);
