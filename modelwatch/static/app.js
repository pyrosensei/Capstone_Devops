"use strict";

const $ = (id) => document.getElementById(id);
const labels = {
  amount: "Transaction amount", transactions_24h: "Transactions in 24 hours",
  account_age_days: "Account age (days)", distance_km: "Distance (km)",
  prediction: "Predicted fraud probability",
};
const percent = (value) => value == null ? "—" : `${(100 * value).toFixed(1)}%`;
const number = (value) => value == null ? "—" : Number(value).toPrecision(3);
let reference = null;

function element(tag, text, cls) {
  const item = document.createElement(tag);
  if (text != null) item.textContent = text;
  if (cls) item.className = cls;
  return item;
}

async function api(url, options) {
  const response = await fetch(url, options);
  const data = await response.json();
  if (!response.ok) {
    const message = Array.isArray(data.detail)
      ? data.detail.map((item) => `${item.loc.at(-1)}: ${item.msg}`).join("; ")
      : data.detail;
    throw Error(message || "The server could not complete this request.");
  }
  return data;
}

function chart(name, values) {
  const card = element("article");
  const signal = values.status === "drift" ? ["Drift detected", "warn"]
    : values.status === "stable" ? ["No drift detected", "good"] : ["Too few rows", "warn"];
  const plot = element("div", null, "plot");
  plot.setAttribute("role", "img");
  plot.setAttribute("aria-label", `${labels[name]}; paired histogram bars comparing reference and current shares.`);
  const max = Math.max(...values.reference, ...values.current, .01);
  values.reference.forEach((value, i) => {
    const pair = element("div", null, "bin");
    const range = `${i === 0 ? "below" : number(values.cuts[i - 1]) + " to"} ${i === values.cuts.length ? "and above" : number(values.cuts[i])}`;
    pair.title = `${range} | Reference ${percent(value)} | Current ${percent(values.current[i])}`;
    for (const height of [value, values.current[i]]) {
      const bar = element("i");
      bar.style.height = `${height / max * 100}%`;
      pair.append(bar);
    }
    plot.append(pair);
  });
  const axis = element("small", null, "axis");
  axis.append(element("span", "Lower values"), element("span", "Higher values"));
  const legend = element("p", "Reference · ", "legend");
  legend.append(element("b", "Current"));
  const details = element("details");
  details.append(element("summary", "Bin values"));
  [...plot.children].forEach((bin) => details.append(element("small", bin.title)));
  card.append(
    element("span", signal[0], `pill ${signal[1]}`), element("h3", labels[name]), plot, axis, legend,
    element("small", `KS ${number(values.ks)} · p ${number(values.p)} · α ${values.alpha} · min. KS ${values.minimum_effect}`),
    element("small", values.status === "drift" ? "Distribution difference exceeds both thresholds."
      : values.status === "stable" ? "This sample does not meet both drift thresholds."
        : "At least 30 rows are required to assess drift."),
    details,
  );
  return card;
}

function render(report) {
  $("reference-f1").textContent = percent(reference.evaluation.f1);
  $("current-f1").textContent = percent(report?.performance?.f1);
  $("f1-note").textContent = report?.performance
    ? `Change vs. reference: ${(report.f1_change * 100).toFixed(1)} pp`
    : "Ground-truth labels required";
  $("flagged").textContent = percent(report?.flagged_rate);
  $("predictions").textContent = report ? `${report.rows} scored transactions` : "No current batch";
  const shifted = report ? Object.values(report.features).filter((feature) => feature.status === "drift").length : 0;
  const insufficient = report && report.rows < 30;
  $("health").textContent = !report ? "Reference view" : report.degraded ? "Performance down"
    : shifted ? "Input drift" : report.prediction_drift.status === "drift" ? "Prediction drift"
      : insufficient ? "Too few rows" : "No drift detected";
  $("source").textContent = !report ? "Run a scenario to compare data"
    : report.source === "uploaded" ? "Uploaded CSV" : "Synthetic demo batch";
  $("charts").replaceChildren();
  $("batch-scores").hidden = !report;
  $("batch-score-list").textContent = report ? report.probabilities.slice(0, 12).map(percent).join(" · ") : "";
  if (report) {
    $("charts").append(...Object.entries(report.features).map(([name, values]) => chart(name, values)),
      chart("prediction", report.prediction_drift));
  }
  const guidance = !report ? "Run a Demo Lab scenario or upload compatible data to see feature comparisons."
    : report.degraded ? "Measured F1 dropped by at least 15 percentage points. Investigate the labeled cases before retraining."
    : shifted ? `${shifted} input distribution(s) changed. Ask what changed in the transaction stream and collect labels before judging accuracy.`
    : insufficient ? "Score results are available. Upload at least 30 rows for a distribution test."
    : report.prediction_drift.status === "drift" ? "The scores shifted. Check for changes in traffic and collect labels to evaluate quality."
    : "No input or score distribution met both drift thresholds.";
  $("notice").textContent = guidance + (report && !report.performance ? " Current accuracy is unavailable without labels." : "");
  $("evaluation").replaceChildren();
  [["accuracy","Accuracy"],["precision","Precision"],["recall","Recall"],["f1","F1"],["roc_auc","ROC-AUC"]].forEach(([key, title]) => {
    const row = element("tr");
    row.append(element("th", title), element("td", percent(reference.evaluation[key])),
      element("td", percent(report?.performance?.[key])));
    $("evaluation").append(row);
  });
  const cm = report?.performance?.confusion_matrix;
  $("confusion").textContent = cm
    ? `Current outcomes · True negatives ${cm[0][0]} · False positives ${cm[0][1]} · False negatives ${cm[1][0]} · True positives ${cm[1][1]}`
    : "Current confusion matrix requires ground-truth labels.";
}

async function system() {
  const data = await api("/api/system");
  $("system-metrics").replaceChildren();
  for (const [label, value] of [["Readiness", data.status], ["Requests", data.requests],
    ["Errors", data.errors], ["Mean latency", `${data.mean_latency_ms.toFixed(2)} ms`]]) {
    const tile = element("article");
    tile.append(element("span", label), element("strong", value));
    $("system-metrics").append(tile);
  }
}

async function action(control, status, busy, work) {
  const controls = Array.isArray(control) ? control : [control];
  controls.forEach((item) => { item.disabled = true; });
  status.classList.remove("error");
  status.textContent = busy;
  try {
    status.textContent = await work();
  } catch (err) {
    status.classList.add("error");
    status.textContent = err.message;
  } finally {
    controls.forEach((item) => { item.disabled = false; });
  }
}

const labControls = [...document.querySelectorAll("#demo button")];
document.querySelectorAll("[data-scenario]").forEach((button) => {
  button.onclick = () => action(labControls, $("activity"), "Scoring synthetic transactions…", async () => {
    const report = await api(`/api/demo/${button.dataset.scenario}`, {method:"POST"});
    render(report);
    await system();
    return `Analyzed ${report.rows} transactions. See Drift Explorer below.`;
  });
});
$("reset").onclick = () => action(labControls, $("activity"), "Resetting…", async () => {
  const response = await api("/api/reset", {method:"POST"});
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
    const report = await api(endpoint, {method:"POST", headers:{"Content-Type":"text/csv"}, body:file});
    render(report);
    await system();
    return `Analyzed ${report.rows} transactions from your CSV.`;
  });
};
$("transaction").onsubmit = (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  action(form.querySelector("button"), $("prediction-result"), "Scoring…", async () => {
    const body = Object.fromEntries(Array.from(new FormData(form), ([key, value]) => [key, Number(value)]));
    const result = await api("/api/predict", {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify(body)});
    await system();
    return `${result.flagged ? "Flagged for review" : "Below threshold"} · ${percent(result.probability)} model score · ${percent(result.threshold)} threshold · ${result.latency_ms.toFixed(2)} ms`;
  });
};
$("refresh").onclick = () => system().catch((err) => {$("system-metrics").textContent = err.message;});

api("/api/reference").then((data) => {
  reference = data;
  $("model-meta").textContent = `${data.version} · ${data.model} · ${data.training_rows.toLocaleString()} synthetic training rows · ${data.evaluation.rows.toLocaleString()} held-out rows · scikit-learn ${data.sklearn}`;
  render(null);
  return system();
}).catch((err) => {$("activity").textContent = err.message;});

let operatorToken;
let savedPolicies = [];

async function refreshPolicies() {
  savedPolicies = await api("/api/policies");
  $("policy-select").replaceChildren(new Option("Default drift policy", ""),
    ...savedPolicies.map((policy) => new Option(policy.name, String(policy.id))));
}

$("policy-select").onchange = () => {
  const selected = savedPolicies.find((p) => String(p.id) === $("policy-select").value);
  if (selected) {
    for (const field of ["name", "alpha", "minimum_effect"]) {
      $("policy-form").elements[field].value = selected[field];
    }
  }
};

$("operator").onsubmit = (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  const body = JSON.stringify(Object.fromEntries(new FormData(form)));
  form.reset();
  action(form.querySelector("button"), $("policy-status"), "Signing in…", async () => {
    const data = await api("/api/operator/login", {method:"POST", headers:{"Content-Type":"application/json"}, body});
    operatorToken = data.token;
    form.hidden = true;
    $("policy-form").hidden = false;
    return "Signed in as operator.";
  });
};

function savePolicy(method) {
  const selected = $("policy-select").value;
  const form = $("policy-form");
  action([...form.querySelectorAll("button")], $("policy-status"), "Saving…", async () => {
    if (method !== "POST" && !selected) throw Error("Select a saved policy next to the CSV upload.");
    if (method !== "DELETE" && !form.reportValidity()) throw Error("Check the policy fields.");
    const body = Object.fromEntries(new FormData(form));
    body.alpha = Number(body.alpha);
    body.minimum_effect = Number(body.minimum_effect);
    const response = await fetch(method === "POST" ? "/api/policies" : `/api/policies/${selected}`, {
      method,
      headers:{"Authorization":`Bearer ${operatorToken}`,"Content-Type":"application/json"},
      body: method === "DELETE" ? undefined : JSON.stringify(body),
    });
    if (!response.ok) {
      if (response.status === 401) {
        $("operator").hidden = false;
        form.hidden = true;
      }
      throw Error(response.status === 401 ? "Sign in again." : "Could not save this policy.");
    }
    await refreshPolicies();
    return "Saved policy list updated.";
  });
}

$("policy-form").onsubmit = (event) => { event.preventDefault(); savePolicy("POST"); };
$("update-policy").onclick = () => savePolicy("PUT");
$("delete-policy").onclick = () => savePolicy("DELETE");
refreshPolicies().catch((err) => { $("policy-status").textContent = err.message; });
