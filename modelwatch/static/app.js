"use strict";

const $ = (id) => document.getElementById(id);
const labels = {
  amount: ["Amount", "Transaction amount"],
  transactions_24h: ["Frequency", "Transactions in 24 hours"],
  account_age_days: ["Account age", "Account age (days)"],
  distance_km: ["Distance", "Distance (km)"],
  prediction: ["Fraud scores", "Predicted fraud probability"],
};
const metrics = {
  accuracy: ["Accuracy", "Share of all transactions classified correctly."],
  precision: ["Precision", "Share of flagged transactions that were actually fraud."],
  recall: ["Recall", "Share of actual fraud transactions the model caught."],
  f1: ["F1", "Harmonic mean of precision and recall."],
  roc_auc: ["ROC-AUC", "How often a randomly chosen fraud case ranks above a non-fraud case."],
};
const icons = {
  overview: "M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z",
  demo: "M9 3h6M10 3v7L4 20h16l-6-10V3M7 15h10",
  drift: "M3 20h18M5 15l5-5 4 3 5-8",
  predict: "M13 2 4 14h7l-1 8 10-12h-7z",
  model: "M5 3h11l3 3v15H5zM8 9h8m-8 4h8m-8 4h5",
  system: "M3 12h5l3-7 3 14 2-7h5",
  policies: "M5 5h14M5 12h14M5 19h14M9 3v4m6 3v4m-5 3v4",
};

const percent = (n) => n == null ? "—" : `${(100 * n).toFixed(1)}%`;
const decimal = (n) => n == null ? "—" : Number(n).toPrecision(3);
const integer = (n) => n.toLocaleString();
let reference;
let savedPolicies = [];
let operatorToken;
const latencySnapshots = [];

function element(tag, text, cls) {
  const node = document.createElement(tag);
  if (text != null) node.textContent = text;
  if (cls) node.className = cls;
  return node;
}

async function api(url, options) {
  let response;
  try {
    response = await fetch(url, options);
  } catch {
    throw Error("Could not reach the API. Check the connection and try again.");
  }
  if (response.status === 204) return null;
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const message = Array.isArray(data.detail)
      ? data.detail.map((item) => `${item.loc.at(-1)}: ${item.msg}`).join(" · ")
      : data.detail;
    const error = Error(message || `The server returned HTTP ${response.status}. Try again.`);
    error.status = response.status;
    throw error;
  }
  return data;
}

function changeView() {
  const name = location.hash.slice(1);
  if (name === "workspace") return;
  const id = Object.hasOwn(icons, name) ? name : "overview";
  document.querySelectorAll(".view").forEach((view) => { view.hidden = view.id !== id; });
  const links = [...document.querySelectorAll(".rail nav a")];
  links.forEach((link) => {
    if (link.hash === `#${id}`) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  });
  $("crumb").textContent = links.find((link) => link.hash === `#${id}`).textContent;
  $("rail").classList.remove("open");
  $("menu").setAttribute("aria-expanded", "false");
  window.scrollTo(0, 0);
}
document.querySelectorAll("[data-icon]").forEach((link) => {
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("fill", "none");
  svg.setAttribute("stroke", "currentColor");
  svg.setAttribute("stroke-width", "1.6");
  svg.setAttribute("stroke-linecap", "round");
  svg.setAttribute("stroke-linejoin", "round");
  svg.setAttribute("aria-hidden", "true");
  const path = document.createElementNS(ns, "path");
  path.setAttribute("d", icons[link.dataset.icon]);
  svg.append(path);
  link.prepend(svg);
});
window.addEventListener("hashchange", () => {
  changeView();
  if (location.hash !== "#workspace") document.querySelector(".view:not([hidden]) h1").focus();
});
document.querySelectorAll(".view h1").forEach((heading) => { heading.tabIndex = -1; });
$("menu").onclick = () => {
  $("menu").setAttribute("aria-expanded", String($("rail").classList.toggle("open")));
};
$("rail").addEventListener("keydown", (event) => {
  if (event.key === "Escape" && $("rail").classList.contains("open")) {
    $("menu").click();
    $("menu").focus();
  }
});
changeView();

function distribution(name, values) {
  const plot = element("div", null, "plot");
  plot.setAttribute("role", "group");
  plot.setAttribute("aria-label", `${labels[name][1]} histogram bins`);
  plot.style.setProperty("--bins", values.reference.length);
  const readout = element("p", "Focus or select a bin to see its exact shares.", "bin-readout");
  readout.setAttribute("aria-live", "polite");
  const max = Math.max(...values.reference, ...values.current, 0.01);
  const format = name === "prediction" ? percent : decimal;
  values.reference.forEach((value, i) => {
    const lower = i === 0 ? "−∞" : format(values.cuts[i - 1]);
    const upper = i === values.cuts.length ? "+∞" : format(values.cuts[i]);
    const description = `${lower} to ${upper} · Reference ${percent(value)} · Current ${percent(values.current[i])}`;
    const bin = element("button", null, "bin");
    bin.type = "button";
    bin.title = description;
    bin.setAttribute("aria-label", description);
    bin.setAttribute("aria-pressed", "false");
    const inspect = () => { readout.textContent = description; };
    bin.onpointerenter = inspect;
    bin.onfocus = inspect;
    bin.onclick = () => {
      [...plot.children].forEach((other) => other.setAttribute("aria-pressed", String(other === bin)));
      inspect();
    };
    for (const height of [value, values.current[i]]) {
      const bar = element("i");
      bar.style.height = `${height / max * 100}%`;
      bin.append(bar);
    }
    plot.append(bin);
  });
  const axis = element("div", null, "axis");
  axis.append(element("span", "Lower values"), element("span", "Higher values"));
  const header = element("div", null, "chart-head");
  const statuses = {
    drift: ["Drift detected", "warn", "The distributions meet both the statistical and effect-size thresholds."],
    stable: ["No drift detected", "good", "The distributions did not meet both drift thresholds."],
    insufficient: ["Too few rows", "warn", "At least 30 scored rows are needed for a drift assessment."],
  };
  const [label, tone, help] = statuses[values.status];
  header.append(element("h3", labels[name][1]), element("span", label, `signal ${tone}`));
  const article = element("article");
  article.append(header, plot, axis, readout,
    element("p", `KS ${decimal(values.ks)} (minimum ${values.minimum_effect}) · p ${decimal(values.p)} (must be below ${values.alpha})`, "ks"),
    element("p", `${help} Each bar shows a share of rows in a reference-defined range.`, "chart-help"));
  return article;
}

function distributions(report) {
  $("feature-tabs").replaceChildren();
  $("batch-scores").hidden = !report;
  if (!report) {
    $("charts").replaceChildren(element("p", "No current batch.", "muted"));
    return;
  }
  const series = { ...report.features, prediction: report.prediction_drift };
  const keys = Object.keys(series);
  const buttons = keys.map((key) => {
    const button = element("button", labels[key][0], series[key].status === "drift" ? "shifted" : "");
    button.type = "button";
    if (series[key].status === "drift") button.setAttribute("aria-label", `${labels[key][0]} (drift detected)`);
    return button;
  });
  function select(i) {
    buttons.forEach((button, index) => button.setAttribute("aria-pressed", String(index === i)));
    $("charts").replaceChildren(distribution(keys[i], series[keys[i]]));
  }
  buttons.forEach((button, i) => { button.onclick = () => select(i); });
  $("feature-tabs").append(...buttons);
  const firstDrift = keys.findIndex((key) => series[key].status === "drift");
  select(Math.max(0, firstDrift));
  $("batch-score-list").textContent = report.probabilities.slice(0, 12).map(percent).join(" · ");
}

function matrix(name, values) {
  const table = element("table");
  const head = element("thead");
  const heading = element("tr");
  ["Actual", "Predicted normal", "Predicted fraud"].forEach((value) => {
    const cell = element("th", value);
    cell.scope = "col";
    heading.append(cell);
  });
  head.append(heading);
  const body = element("tbody");
  const classes = ["Normal", "Fraud"];
  values.forEach((pair, y) => {
    const row = element("tr");
    const label = element("th", classes[y]);
    label.scope = "row";
    row.append(label, ...pair.map((n, x) => element("td", integer(n), x === y ? "match" : "miss")));
    body.append(row);
  });
  table.append(element("caption", name), head, body);
  return table;
}

function render(report) {
  $("reference-f1").textContent = percent(reference.evaluation.f1);
  $("current-f1").textContent = percent(report?.performance?.f1);
  $("f1-note").textContent = report?.performance ? `Change vs. reference: ${(report.f1_change * 100).toFixed(1)} pp` : "Ground-truth labels required";
  $("flagged").textContent = percent(report?.flagged_rate);
  $("predictions").textContent = report ? `${integer(report.rows)} scored transactions` : "No current batch";
  const shifted = report ? Object.values(report.features).filter((item) => item.status === "drift").length : 0;
  const outcome = !report ? ["Reference view", "", "Run a Demo Lab scenario or upload compatible data to see feature comparisons."]
    : report.degraded ? ["Performance down", "bad", "Measured F1 dropped by at least 15 percentage points. Review the labeled misses before retraining."]
      : shifted ? ["Input drift", "warn", `${shifted} input distribution(s) changed. Inspect the affected features and use labels to judge model quality.`]
        : report.rows < 30 ? ["Too few rows", "warn", "Use at least 30 scored rows for a distribution test."]
          : report.prediction_drift.status === "drift" ? ["Prediction drift", "warn", "Fraud scores shifted. Check traffic patterns and evaluate with labels."]
            : ["No drift detected", "good", "No input or score distribution met both drift thresholds."];
  const [health, tone, guidance] = outcome;
  const performance = report && !report.performance ? " Current predictive performance (including accuracy) is unavailable without ground-truth labels."
    : report?.performance && report.f1_change > 0 ? ` Current F1 is higher by ${(report.f1_change * 100).toFixed(1)} percentage points on this batch.` : "";
  $("health").textContent = health;
  $("health").className = `health ${tone}`;
  $("source").textContent = !report ? "Run a scenario to compare data" : report.source === "uploaded" ? "Uploaded CSV" : "Synthetic demo batch";
  for (const id of ["notice", "overview-notice", "lab-notice"]) $(id).textContent = guidance + performance;
  $("lab-health").textContent = health;
  $("lab-result").hidden = !report;
  distributions(report);
  $("evaluation").replaceChildren(...Object.entries(metrics).map(([key, [title, definition]]) => {
    const row = element("tr");
    const name = element("th", title);
    name.scope = "row";
    name.title = definition;
    row.append(name, element("td", percent(reference.evaluation[key])), element("td", percent(report?.performance?.[key])));
    return row;
  }));
  $("evaluation-note").textContent = !report ? "Run a batch to compare evaluation results." : report.performance
    ? "Precision tracks the correctness of flagged cases. Recall tracks how many actual fraud cases were caught."
    : "Ground-truth labels are required to evaluate current predictions.";
  $("confusion").replaceChildren(matrix("Reference", reference.evaluation.confusion_matrix),
    report?.performance ? matrix("Current batch", report.performance.confusion_matrix)
      : element("p", "The current confusion matrix requires a labeled batch.", "muted"));
}

function showLatencySnapshot(milliseconds) {
  latencySnapshots.push(milliseconds);
  if (latencySnapshots.length > 12) latencySnapshots.shift();
  const peak = Math.max(1, ...latencySnapshots);
  $("latency-snapshots").replaceChildren(...latencySnapshots.map((value) => {
    const sample = element("div", null, "latency-sample");
    const bar = element("span");
    bar.style.height = `${Math.max(2, value / peak * 62)}px`;
    sample.append(bar, element("small", `${value.toFixed(2)} ms`));
    return sample;
  }));
}

async function system() {
  try {
    const data = await api("/api/system");
    $("system-metrics").replaceChildren();
    for (const [label, value] of [["Readiness", data.status], ["API requests", integer(data.requests)],
      ["API errors", integer(data.errors)], ["Mean request latency", `${data.mean_latency_ms.toFixed(2)} ms`],
      ["Transactions scored", integer(data.predictions)]]) {
      const tile = element("article");
      tile.append(element("span", label), element("strong", value));
      $("system-metrics").append(tile);
    }
    showLatencySnapshot(data.mean_latency_ms);
    $("api-state").className = "connection good";
    $("api-state").textContent = "API ready";
    $("system-note").textContent = "Request counts and average response time accumulate for this process. A restart clears these totals.";
  } catch (error) {
    $("api-state").className = "connection bad";
    $("api-state").textContent = "API unavailable";
    $("system-note").textContent = error.message;
  }
}

async function action(controls, status, busy, work) {
  controls.forEach((control) => { control.disabled = true; });
  status.classList.remove("error");
  status.textContent = busy;
  try {
    status.textContent = await work();
  } catch (error) {
    status.classList.add("error");
    status.textContent = error.message;
  } finally {
    controls.forEach((control) => { control.disabled = false; });
  }
}

const labControls = [...document.querySelectorAll("#demo button")];
document.querySelectorAll("[data-scenario]").forEach((button) => {
  button.onclick = () => action(labControls, $("activity"), "Scoring synthetic transactions…", async () => {
    const report = await api(`/api/demo/${button.dataset.scenario}`, {method: "POST"});
    render(report);
    void system();
    return `Analyzed ${integer(report.rows)} synthetic transactions.`;
  });
});
$("reset").onclick = () => action(labControls, $("activity"), "Resetting…", async () => {
  const response = await api("/api/reset", {method: "POST"});
  reference = response.reference;
  render(response.report);
  $("upload").reset();
  return "Reference view restored.";
});
$("upload").onsubmit = (event) => {
  event.preventDefault();
  const file = $("csv").files[0];
  if (!file) return;
  action(labControls, $("activity"), "Validating CSV and scoring transactions…", async () => {
    const selected = $("policy-select").value;
    const endpoint = selected ? `/api/batch?policy_id=${encodeURIComponent(selected)}` : "/api/batch";
    const report = await api(endpoint, {method: "POST", headers: {"Content-Type": "text/csv"}, body: file});
    render(report);
    void system();
    return `Analyzed ${integer(report.rows)} transactions from your CSV.`;
  });
};
$("transaction").onsubmit = (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  action([form.querySelector("button")], $("prediction-result"), "Scoring…", async () => {
    const body = Object.fromEntries(Array.from(new FormData(form), ([key, value]) => [key, Number(value)]));
    const result = await api("/api/predict", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(body)});
    $("risk-track").style.setProperty("--score", `${result.probability * 100}%`);
    $("risk-track").style.setProperty("--threshold", `${result.threshold * 100}%`);
    $("risk").hidden = false;
    void system();
    return `${result.flagged ? "Flagged for review" : "Below threshold"} · ${percent(result.probability)} model score · ${percent(result.threshold)} threshold · ${result.latency_ms.toFixed(2)} ms`;
  });
};
$("refresh").onclick = () => action([$("refresh")], $("system-note"), "Refreshing…", async () => {
  await system();
  return $("system-note").textContent;
});

function selectedPolicy() {
  const selected = savedPolicies.find((policy) => String(policy.id) === $("operator-select").value);
  $("policy-summary").textContent = selected ? `p < ${selected.alpha} and KS ≥ ${selected.minimum_effect}.` : "Default: p < 0.01 and KS ≥ 0.10.";
  if (selected) {
    for (const field of ["name", "alpha", "minimum_effect"]) $("policy-form").elements[field].value = selected[field];
  }
}
async function refreshPolicies(choose = $("operator-select").value) {
  savedPolicies = await api("/api/policies");
  for (const [id, placeholder, selected] of [
    ["policy-select", "Default drift policy", $("policy-select").value],
    ["operator-select", "Choose a policy", choose],
  ]) {
    const select = $(id);
    select.replaceChildren(new Option(placeholder, ""), ...savedPolicies.map((policy) => new Option(policy.name, String(policy.id))));
    select.value = savedPolicies.some((policy) => String(policy.id) === selected) ? selected : "";
  }
  selectedPolicy();
}
function setOperator(token) {
  operatorToken = token;
  $("operator").hidden = Boolean(token);
  $("policy-form").hidden = !token;
}
$("operator-select").onchange = selectedPolicy;
$("operator").onsubmit = (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  const body = JSON.stringify(Object.fromEntries(new FormData(form)));
  form.reset();
  action([form.querySelector("button")], $("policy-status"), "Signing in…", async () => {
    const data = await api("/api/operator/login", {method: "POST", headers: {"Content-Type": "application/json"}, body});
    setOperator(data.token);
    $("policy-form").elements.name.focus();
    return "Signed in as operator.";
  });
};
$("sign-out").onclick = () => {
  setOperator(undefined);
  $("policy-status").classList.remove("error");
  $("policy-status").textContent = "Signed out.";
  $("operator-password").focus();
};
function savePolicy(method) {
  const selected = $("operator-select").value;
  const form = $("policy-form");
  action([...form.querySelectorAll("button")], $("policy-status"), "Saving policy…", async () => {
    if (method !== "POST" && !selected) throw Error("Choose a saved policy to edit or delete.");
    if (method !== "DELETE" && !form.reportValidity()) throw Error("Check the policy fields.");
    const body = Object.fromEntries(new FormData(form));
    body.alpha = Number(body.alpha);
    body.minimum_effect = Number(body.minimum_effect);
    let response;
    try {
      response = await api(method === "POST" ? "/api/policies" : `/api/policies/${selected}`, {
        method, headers: {"Authorization": `Bearer ${operatorToken}`, "Content-Type": "application/json"},
        body: method === "DELETE" ? undefined : JSON.stringify(body),
      });
    } catch (error) {
      if (error.status === 401) setOperator(undefined);
      throw error;
    }
    if (method === "DELETE") form.reset();
    await refreshPolicies(response?.id == null ? "" : String(response.id));
    return {POST: "Policy created.", PUT: "Policy updated.", DELETE: "Policy deleted."}[method];
  });
}
$("policy-form").onsubmit = (event) => { event.preventDefault(); savePolicy("POST"); };
$("update-policy").onclick = () => savePolicy("PUT");
$("delete-policy").onclick = () => savePolicy("DELETE");

labControls.forEach((control) => { control.disabled = true; });
api("/api/reference").then((data) => {
  reference = data;
  $("hero-model").textContent = data.version;
  $("hero-threshold").textContent = percent(data.threshold);
  $("hero-rows").textContent = `${integer(data.evaluation.rows)} held-out rows`;
  $("model-meta").textContent = `${data.version} · ${data.model} · ${integer(data.training_rows)} synthetic training rows · ${integer(data.evaluation.rows)} held-out rows · scikit-learn ${data.sklearn}`;
  render(null);
  labControls.forEach((control) => { control.disabled = false; });
}).catch((error) => {
  $("activity").textContent = error.message;
  $("overview-notice").textContent = error.message;
});
void system();
refreshPolicies().catch((error) => { $("policy-status").textContent = error.message; });
