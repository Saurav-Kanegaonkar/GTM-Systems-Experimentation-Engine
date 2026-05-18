const DATA_PATHS = {
  experiments: "data/entities.csv",
  queue: "analysis/outputs/priority_queue.csv",
  actions: "data/recommended_actions.csv",
  quality: "data/data_quality_checks.csv",
  events: "data/source_events.csv",
};

const currency = new Intl.NumberFormat("en-US", {
  style: "currency",
  currency: "USD",
  maximumFractionDigits: 0,
});

const number = new Intl.NumberFormat("en-US");

function parseCsv(text) {
  const lines = text.trim().split(/\r?\n/);
  const headers = splitCsvLine(lines.shift());
  return lines.map((line) => {
    const values = splitCsvLine(line);
    return headers.reduce((row, header, index) => {
      row[header] = values[index] ?? "";
      return row;
    }, {});
  });
}

function splitCsvLine(line) {
  const values = [];
  let current = "";
  let quoted = false;

  for (const char of line) {
    if (char === '"') {
      quoted = !quoted;
    } else if (char === "," && !quoted) {
      values.push(current);
      current = "";
    } else {
      current += char;
    }
  }

  values.push(current);
  return values;
}

async function loadCsv(path) {
  const response = await fetch(path);
  if (!response.ok) {
    throw new Error(`Could not load ${path}`);
  }
  return parseCsv(await response.text());
}

function decisionClass(decision) {
  if (decision === "Scale") return "scale";
  if (decision === "Fix instrumentation") return "fix";
  if (decision === "Retest") return "retest";
  if (decision === "Pause") return "pause";
  return "monitor";
}

function renderSummary(queue, actions) {
  const top = queue[0];
  const scaleReady = queue.filter((item) => item.decision === "Scale").length;
  const pipeline = queue.reduce((sum, item) => sum + Number(item.treatment_pipeline), 0);
  const saved = queue.reduce((sum, item) => sum + Number(item.manual_hours_saved_weekly), 0);
  const avgLift = queue.reduce((sum, item) => sum + Number(item.lift_pct), 0) / queue.length;
  const readyActions = actions.filter((item) => item.status === "Ready").length;

  const metrics = [
    ["Top system score", top.system_score, `${top.experiment_id} is currently ${top.decision.toLowerCase()}.`],
    ["Scale ready tests", scaleReady, "Experiments cleared for promotion into a durable playbook."],
    ["Modeled pipeline", compactMoney(pipeline), "Treatment pipeline in the synthetic experiment set."],
    ["Hours saved weekly", `${saved.toFixed(0)}h`, `${readyActions} automation actions are ready for execution.`],
    ["Average lift", `${avgLift.toFixed(1)}%`, "Treatment opportunity lift versus matched control cohorts."],
  ];

  document.querySelector("#summary-metrics").innerHTML = metrics
    .slice(0, 4)
    .map(([label, value, detail]) => `<article class="metric"><span>${label}</span><strong>${value}</strong><p>${detail}</p></article>`)
    .join("");
}

function compactMoney(value) {
  if (value >= 1000000) return `$${(value / 1000000).toFixed(1)}M`;
  if (value >= 1000) return `$${(value / 1000).toFixed(0)}K`;
  return currency.format(value);
}

function renderQueue(queue) {
  document.querySelector("#queue-count").textContent = `${queue.length} scored tests`;
  document.querySelector("#priority-rows").innerHTML = queue
    .slice(0, 12)
    .map(
      (item) => `
        <tr>
          <td><strong>${item.experiment_id}</strong><br><span>${item.persona} / ${item.icp_tier}</span></td>
          <td>${item.motion}<br><span>${item.channel}</span></td>
          <td><span class="pill ${decisionClass(item.decision)}">${item.decision}</span></td>
          <td>${Number(item.lift_pct).toFixed(1)}%</td>
          <td>${Number(item.readiness_score).toFixed(1)}</td>
          <td>${item.owner}</td>
        </tr>
      `
    )
    .join("");
}

function renderDecisionBars(queue) {
  const counts = queue.reduce((result, item) => {
    result[item.decision] = (result[item.decision] || 0) + 1;
    return result;
  }, {});
  const max = Math.max(...Object.values(counts));
  document.querySelector("#decision-bars").innerHTML = Object.entries(counts)
    .sort((a, b) => b[1] - a[1])
    .map(
      ([decision, count]) => `
        <div class="bar-row">
          <div class="bar-meta"><span>${decision}</span><span>${count}</span></div>
          <div class="track"><div class="fill" style="width:${(count / max) * 100}%"></div></div>
        </div>
      `
    )
    .join("");
}

function renderExperimentLab(experiments, queue) {
  const queueById = Object.fromEntries(queue.map((item) => [item.experiment_id, item]));
  const featured = [...experiments]
    .map((experiment) => ({ ...experiment, ...queueById[experiment.experiment_id] }))
    .sort((a, b) => Number(b.system_score) - Number(a.system_score))
    .slice(0, 9);

  document.querySelector("#experiment-cards").innerHTML = featured
    .map(
      (item) => `
        <article class="experiment-card">
          <span class="pill ${decisionClass(item.decision)}">${item.decision}</span>
          <h3>${item.motion_name}</h3>
          <p>${item.hypothesis}</p>
          <div class="split-stats">
            <div><span>Treatment</span><strong>${number.format(Number(item.treatment_opportunities))} opps</strong></div>
            <div><span>Control</span><strong>${number.format(Number(item.control_opportunities))} opps</strong></div>
            <div><span>Lift</span><strong>${Number(item.lift_pct).toFixed(1)}%</strong></div>
            <div><span>Confidence</span><strong>${Number(item.confidence).toFixed(2)}</strong></div>
          </div>
          <p><strong>Next:</strong> ${item.next_action}</p>
        </article>
      `
    )
    .join("");
}

function renderGuardrails(quality, actions, events, queue) {
  const failed = quality.filter((item) => item.status !== "Pass");
  const passRate = ((quality.length - failed.length) / quality.length) * 100;
  document.querySelector("#quality-health").textContent = `${passRate.toFixed(0)}% pass rate`;

  const groupedQuality = Object.values(
    quality.reduce((result, item) => {
      if (!result[item.check_name]) {
        result[item.check_name] = { ...item, total: 0, score: 0, warnings: 0 };
      }
      result[item.check_name].total += 1;
      result[item.check_name].score += Number(item.score);
      if (item.status !== "Pass") result[item.check_name].warnings += 1;
      return result;
    }, {})
  ).sort((a, b) => b.warnings - a.warnings || a.score / a.total - b.score / b.total);

  document.querySelector("#quality-list").innerHTML = groupedQuality
    .slice(0, 6)
    .map(
      (item) => `
        <article class="quality-item">
          <div>
            <strong>${item.check_name}</strong>
            <p>${item.definition}. ${item.warnings} warnings or failures across experiments.</p>
          </div>
          <div class="score">${(item.score / item.total).toFixed(0)}</div>
        </article>
      `
    )
    .join("");

  const queueById = Object.fromEntries(queue.map((item) => [item.experiment_id, item]));
  const rankedActions = [...actions]
    .map((action) => ({
      ...action,
      score: Number(action.expected_lift_pct) / Math.max(1, Number(action.effort_hours)),
      decision: queueById[action.experiment_id]?.decision || "Monitor",
    }))
    .sort((a, b) => b.score - a.score)
    .slice(0, 8);

  document.querySelector("#action-list").innerHTML = rankedActions
    .map(
      (item) => `
        <article class="action-item">
          <div>
            <strong>${item.action_type}</strong>
            <p>${item.description}</p>
            <span>${item.experiment_id} / ${item.decision} / dependency: ${item.dependency}</span>
          </div>
          <div class="score">${Number(item.expected_lift_pct).toFixed(1)}%</div>
        </article>
      `
    )
    .join("");

  const highEvents = [...events]
    .filter((event) => event.severity === "High")
    .sort((a, b) => Number(b.estimated_pipeline_at_risk) - Number(a.estimated_pipeline_at_risk))
    .slice(0, 6);

  document.querySelector("#event-list").innerHTML = highEvents
    .map(
      (item) => `
        <article class="event-item">
          <span>${item.event_date} / ${item.source_system}</span>
          <strong>${item.event_type}</strong>
          <p>${item.experiment_id} has ${currency.format(Number(item.estimated_pipeline_at_risk))} in modeled pipeline at risk.</p>
        </article>
      `
    )
    .join("");
}

function wireTabs() {
  document.querySelectorAll(".tab").forEach((button) => {
    button.addEventListener("click", () => {
      activateView(button.dataset.view);
      history.replaceState(null, "", `#${button.dataset.view}`);
    });
  });
  activateView(location.hash.replace("#", "") || "control");
  window.addEventListener("hashchange", () => activateView(location.hash.replace("#", "") || "control"));
}

function activateView(viewName) {
  const nextView = document.querySelector(`#${viewName}`) ? viewName : "control";
  document.querySelectorAll(".tab").forEach((tabButton) => {
    tabButton.classList.toggle("active", tabButton.dataset.view === nextView);
  });
  document.querySelectorAll(".view").forEach((view) => {
    view.classList.toggle("active", view.id === nextView);
  });
}

async function init() {
  wireTabs();
  const [experiments, queue, actions, quality, events] = await Promise.all([
    loadCsv(DATA_PATHS.experiments),
    loadCsv(DATA_PATHS.queue),
    loadCsv(DATA_PATHS.actions),
    loadCsv(DATA_PATHS.quality),
    loadCsv(DATA_PATHS.events),
  ]);

  renderSummary(queue, actions);
  renderQueue(queue);
  renderDecisionBars(queue);
  renderExperimentLab(experiments, queue);
  renderGuardrails(quality, actions, events, queue);
}

init().catch((error) => {
  document.body.innerHTML = `<main class="app-shell"><h1>Data failed to load</h1><p>${error.message}</p></main>`;
});
