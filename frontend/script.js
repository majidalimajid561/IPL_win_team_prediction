// ===== Settings: change API_BASE after you deploy the backend =====
const API_BASE = "https://ipl-win-team-prediction.vercel.app";   // no "/" at the end
const PREDICT_PATH = "/predition";             // must match the route in main.py
const REQUEST_TIMEOUT_MS = 60000;            // a sleeping server can be slow

// Same limits as the Pydantic model (IPL)
const LIMITS = {
  target: { min: 1, max: 300 },
  score: { min: 0, max: 300 },
  overs: { min: 0, max: 19 },
  balls: { min: 0, max: 5 },
  wickets: { min: 0, max: 9 }
};

// These lists must match the Literal types in your Pydantic model.
// The colours are approximate team colours; "alt" is used when both teams look alike.
const TEAMS = {
  "Chennai Super Kings": { code: "CSK", color: "#f9b21d", alt: "#0b3c7d" },
  "Delhi Capitals": { code: "DC", color: "#17479e", alt: "#ef1b23" },
  "Kings XI Punjab": { code: "KXIP", color: "#d71920", alt: "#a7a9ac" },
  "Kolkata Knight Riders": { code: "KKR", color: "#3b2a70", alt: "#d9a521" },
  "Mumbai Indians": { code: "MI", color: "#0b4f9c", alt: "#d1ab3e" },
  "Rajasthan Royals": { code: "RR", color: "#e5197d", alt: "#254aa5" },
  "Royal Challengers Bangalore": { code: "RCB", color: "#c8102e", alt: "#c9a227" },
  "Sunrisers Hyderabad": { code: "SRH", color: "#f26a21", alt: "#1c1c1c" }
};
const CITIES = [
  "Chennai", "Mumbai", "Bangalore", "Jaipur", "Chandigarh", "Dharamsala", "Mohali", "Delhi", "Kolkata",
  "Centurion", "Hyderabad", "Johannesburg", "Kimberley", "Pune", "Ranchi", "Durban", "Indore", "Abu Dhabi",
  "East London", "Visakhapatnam", "Bloemfontein", "Bengaluru", "Cuttack", "Ahmedabad", "Cape Town",
  "Sharjah", "Raipur", "Port Elizabeth", "Nagpur"
];
const DEFAULTS = { bat: "Mumbai Indians", bowl: "Chennai Super Kings", city: "Mumbai" };
const FIELD_NAMES = ["bowling_team", "city", "target", "curr_score", "overs", "balls", "wickets"];
const FIELD_LABELS = {
  batting_team: "Batting team", bowling_team: "Bowling team", city: "City",
  target: "Target", curr_score: "Current score", over: "Overs", wickets: "Wickets"
};

const form = document.getElementById("matchForm");
const $ = (id) => document.getElementById(id);
const predictBtn = $("predictBtn");
const f = form.elements;

let requestId = 0;   // every new request or edit gets a new number; old replies are ignored

// ----- Small helpers -----
const parseNumber = (raw) => { const t = String(raw).trim(); return t === "" ? NaN : Number(t); };   // empty must not become 0
const isWhole = (n, min, max) => Number.isInteger(n) && n >= min && n <= max;
const fmt = (n, digits = 0) => Number.isFinite(n)
  ? n.toLocaleString("en-IN", { minimumFractionDigits: digits, maximumFractionDigits: digits }) : "—";

function rgb(hex) { const n = parseInt(hex.slice(1), 16); return [n >> 16, (n >> 8) & 255, n & 255]; }
function luminance(hex) {
  const [r, g, b] = rgb(hex).map((c) => { const s = c / 255; return s <= 0.03928 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4; });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}
function readableOn(hex) {   // dark or white text, whichever contrasts more with the colour
  const l = luminance(hex);
  return (1.05) / (l + 0.05) > (l + 0.05) / (luminance("#0e1726") + 0.05) ? "#ffffff" : "#0e1726";
}
function colorDistance(a, b) { const [p, q] = [rgb(a), rgb(b)]; return Math.hypot(p[0] - q[0], p[1] - q[1], p[2] - q[2]); }

// ----- Build the form controls -----
function fillSelect(select, values, selected) {
  const fragment = document.createDocumentFragment();
  for (const value of values) {
    const option = new Option(value, value);
    option.defaultSelected = value === selected;   // so "Clear form" returns to this choice
    fragment.append(option);
  }
  select.replaceChildren(fragment);
  select.value = selected;
}
fillSelect(f.batting_team, Object.keys(TEAMS), DEFAULTS.bat);
fillSelect(f.bowling_team, Object.keys(TEAMS), DEFAULTS.bowl);
fillSelect(f.city, [...CITIES].sort(), DEFAULTS.city);

for (let i = LIMITS.wickets.min; i <= LIMITS.wickets.max; i++) {
  const label = document.createElement("label");
  const input = document.createElement("input");
  input.type = "radio"; input.name = "wickets"; input.value = String(i);
  input.defaultChecked = i === 0; input.setAttribute("aria-label", `${i} wickets lost`);
  const text = document.createElement("span"); text.textContent = String(i);
  label.append(input, text);
  $("wicketChips").append(label);
}

// ----- Reading and checking the form -----
function readForm() {
  return {
    bat: f.batting_team.value, bowl: f.bowling_team.value, city: f.city.value,
    target: parseNumber(f.target.value), score: parseNumber(f.curr_score.value),
    overs: parseNumber(f.overs.value), balls: parseNumber(f.balls.value),
    wickets: parseNumber(f.wickets.value)
  };
}

function validate(v) {
  const L = LIMITS, e = {};
  if (v.bat === v.bowl) e.bowling_team = "Choose two different teams.";
  if (!v.city) e.city = "Choose a city.";
  if (!isWhole(v.target, L.target.min, L.target.max)) e.target = `Enter a whole number from ${L.target.min} to ${L.target.max}.`;
  if (!isWhole(v.score, L.score.min, L.score.max)) e.curr_score = `Enter a whole number from ${L.score.min} to ${L.score.max}.`;
  else if (isWhole(v.target, L.target.min, L.target.max) && v.score >= v.target) e.curr_score = "The score must be below the target. Otherwise the chase is over.";
  if (!isWhole(v.overs, L.overs.min, L.overs.max)) e.overs = `Enter a whole number from ${L.overs.min} to ${L.overs.max}.`;
  if (!isWhole(v.balls, L.balls.min, L.balls.max)) e.balls = `Enter a whole number from ${L.balls.min} to ${L.balls.max}.`;
  if (!isWhole(v.wickets, L.wickets.min, L.wickets.max)) e.wickets = `Choose the wickets lost, ${L.wickets.min} to ${L.wickets.max}.`;
  return e;
}

const control = (name) => { const c = f[name]; return c instanceof RadioNodeList ? c[0] : c; };
function showErrors(errors) {
  FIELD_NAMES.forEach((name) => {
    form.querySelector(`[data-for="${name}"]`).textContent = errors[name] || "";
    control(name).setAttribute("aria-invalid", Boolean(errors[name]));
  });
}
function clearError(name) {
  const note = form.querySelector(`[data-for="${name}"]`);
  if (note) note.textContent = "";
  if (f[name]) control(name).removeAttribute("aria-invalid");
}

// ----- Live scoreboard (the same formulas as the backend) -----
function derive(v) {
  const ballsBowled = isWhole(v.overs, 0, 19) && isWhole(v.balls, 0, 5) ? v.overs * 6 + v.balls : NaN;
  const ballsLeft = 120 - ballsBowled;
  const runsLeft = v.target - v.score;
  return {
    runsLeft: runsLeft > 0 ? runsLeft : NaN,
    ballsLeft: ballsLeft > 0 ? ballsLeft : NaN,
    wicketsLeft: isWhole(v.wickets, 0, 9) ? 10 - v.wickets : NaN,
    crr: ballsBowled > 0 ? (v.score * 6) / ballsBowled : NaN,
    rrr: runsLeft > 0 && ballsLeft > 0 ? (runsLeft * 6) / ballsLeft : NaN
  };
}

function renderScoreboard() {
  const d = derive(readForm());
  $("factRuns").textContent = fmt(d.runsLeft);
  $("factBalls").textContent = fmt(d.ballsLeft);
  $("factWickets").textContent = fmt(d.wicketsLeft);
  $("rrrVal").textContent = fmt(d.rrr, 2);
  $("crrVal").textContent = fmt(d.crr, 2);
  const scale = Math.max(12, d.crr || 0, d.rrr || 0);   // a shared scale so the two bars compare fairly
  $("rrrFill").style.width = Number.isFinite(d.rrr) ? `${Math.min(100, (d.rrr / scale) * 100)}%` : "0%";
  $("crrFill").style.width = Number.isFinite(d.crr) ? `${Math.min(100, (d.crr / scale) * 100)}%` : "0%";
}

// ----- Team colours and the match banner -----
function applyTheme() {
  const v = readForm();
  const bat = TEAMS[v.bat], bowl = TEAMS[v.bowl];
  const batColor = bat.color;
  let bowlColor = bowl.color;
  if (v.bat === v.bowl || colorDistance(batColor, bowlColor) < 60) bowlColor = bowl.alt;   // two similar colours: use the other one
  const root = document.documentElement.style;
  root.setProperty("--bat", batColor);
  root.setProperty("--bat-ink", readableOn(batColor));
  root.setProperty("--bowl", bowlColor);
  root.setProperty("--bowl-ink", readableOn(bowlColor));

  const hasTarget = isWhole(v.target, LIMITS.target.min, LIMITS.target.max);
  $("nameBat").textContent = v.bat;
  $("nameBowl").textContent = v.bowl;
  $("roleBat").textContent = hasTarget ? `Chasing ${v.target}` : "Chasing";
  $("roleBowl").textContent = hasTarget ? `Defending ${v.target}` : "Defending";
  $("batCode").textContent = bat.code;
  $("bowlCode").textContent = bowl.code;
}

// ----- Win probability bar -----
function setOdds(batProbability) {   // a number from 0 to 1, or null for "no prediction"
  const bar = $("probBar");
  if (batProbability === null) {
    bar.dataset.state = "idle";
    $("segBat").style.flexBasis = "50%";
    $("segBowl").style.flexBasis = "50%";
    $("batPct").textContent = "—";
    $("bowlPct").textContent = "—";
    bar.setAttribute("aria-label", "No prediction yet");
    return;
  }
  const v = readForm();
  const batPct = Math.round(batProbability * 100), bowlPct = 100 - batPct;   // always adds up to 100
  bar.dataset.state = "done";
  $("segBat").style.flexBasis = `${batPct}%`;
  $("segBowl").style.flexBasis = `${bowlPct}%`;
  $("batPct").textContent = `${batPct}%`;
  $("bowlPct").textContent = `${bowlPct}%`;
  bar.setAttribute("aria-label", `${v.bat} ${batPct} percent, ${v.bowl} ${bowlPct} percent`);
}

function setVerdict(text, isError = false) {
  const el = $("verdict");
  el.textContent = text;
  el.style.color = isError ? "var(--err)" : "";
}

function resetResult() {
  setOdds(null);
  setVerdict("Fill in the match details, then select Predict.");
}

function verdictFor(v, batPct) {
  if (batPct >= 45 && batPct <= 55) return "Too close to call. Either side can win from here.";
  return batPct > 55 ? `${v.bat} are favourites to chase down ${v.target}.` : `${v.bowl} are favourites to defend ${v.target}.`;
}

// ----- Talking to the API -----
async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, { ...options, signal: AbortSignal.timeout(REQUEST_TIMEOUT_MS) });
  const body = await response.json().catch(() => null);
  return { ok: response.ok, status: response.status, body };
}

function setStatus(state, text) {
  $("apiStatus").dataset.state = state;
  $("apiStatus").textContent = text;
}

async function checkHealth() {
  try {
    const { ok, status } = await request("/health");
    if (!ok) throw new Error(`Status ${status}`);
    setStatus("online", "API online");
  } catch (error) {
    console.error("Health check failed:", error);
    setStatus("offline", "API unreachable");
  }
}

function errorMessage(status, body) {
  if (status === 422 && Array.isArray(body?.detail)) {
    return body.detail.map((item) => {
      const label = FIELD_LABELS[item.loc?.at(-1)];
      const message = String(item.msg).replace(/^Value error, /, "");
      return label ? `${label}: ${message}` : message;
    }).join(". ");
  }
  if (status === 404) return `The route ${PREDICT_PATH} was not found. Check the route name in main.py.`;
  if (status >= 500) return "The server could not make a prediction. Check the backend terminal or logs.";
  return `The request failed with status ${status}. Check the API address and route.`;
}

// ----- Submit -----
form.addEventListener("submit", async (event) => {
  event.preventDefault();

  const v = readForm();
  const errors = validate(v);
  showErrors(errors);
  if (Object.keys(errors).length) {
    resetResult();
    form.querySelector('[aria-invalid="true"]')?.focus();
    return;
  }

  const payload = {
    batting_team: v.bat, bowling_team: v.bowl, city: v.city,
    target: v.target, curr_score: v.score,
    over: Number(`${v.overs}.${v.balls}`),   // cricket notation: 14.2 means 14 overs and 2 balls
    wickets: v.wickets
  };

  const myId = ++requestId;
  predictBtn.disabled = true;
  predictBtn.textContent = "Predicting…";
  setOdds(null);
  setVerdict("Asking the model. The first request after a pause can be slow.");

  try {
    const { ok, status, body } = await request(PREDICT_PATH, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });
    if (myId !== requestId) return;

    if (!ok) { setVerdict(errorMessage(status, body), true); return; }

    const batProbability = body?.batting_team?.win_probability;
    const bowlProbability = body?.bowling_team?.win_probability;
    if (![batProbability, bowlProbability].every((n) => typeof n === "number" && n >= 0 && n <= 1)) {
      setVerdict("The API sent probabilities this page cannot read.", true);
      return;
    }

    setStatus("online", "API online");
    setOdds(batProbability);
    setVerdict(verdictFor(v, Math.round(batProbability * 100)));
    if (window.matchMedia("(max-width: 900px)").matches) {
      $("probBar").scrollIntoView({ block: "center", behavior: window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
    }
  } catch (error) {
    if (myId !== requestId) return;
    console.error(error);
    setVerdict(error.name === "TimeoutError"
      ? "The server took too long. Try again."
      : "Could not reach the API. Check that it is running and that CORS allows this page.", true);
  } finally {
    if (myId === requestId) restoreButton();
  }
});

function restoreButton() {
  predictBtn.disabled = false;
  predictBtn.textContent = "Predict";
}

// ----- Keeping the page in step with the form -----
function refresh() {
  requestId++;            // any edit makes the old prediction out of date
  restoreButton();
  applyTheme();
  renderScoreboard();
  resetResult();
}

form.addEventListener("input", (event) => {
  if (event.target.name) clearError(event.target.name);
  if (event.target.name === "batting_team") clearError("bowling_team");
  refresh();
});

form.addEventListener("reset", () => {
  showErrors({});
  setTimeout(refresh, 0);   // the browser restores the default values after this event (Clear button)
});

$("swapBtn").addEventListener("click", () => {
  const first = f.batting_team.value;
  f.batting_team.value = f.bowling_team.value;
  f.bowling_team.value = first;
  clearError("bowling_team");
  refresh();
});

$("sampleBtn").addEventListener("click", () => {
  f.batting_team.value = "Mumbai Indians";
  f.bowling_team.value = "Chennai Super Kings";
  f.city.value = "Mumbai";
  f.target.value = "187";
  f.curr_score.value = "120";
  f.overs.value = "14";
  f.balls.value = "2";
  f.wickets.value = "4";
  showErrors({});
  refresh();
});

// ----- Start -----
applyTheme();
renderScoreboard();
resetResult();
checkHealth();
