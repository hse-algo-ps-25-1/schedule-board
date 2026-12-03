
const catalog = JSON.parse(document.getElementById("team-catalog").textContent);
const roles = ["generator", "validator", "strategy"];
const roleTitle = {
  generator: "генератор",
  validator: "валидатор",
  strategy: "стратегия",
};

const state = {
  model: null,
  graph: null,
  parameters: null,
};

const message = document.getElementById("message");

document.querySelectorAll('input[name="model"]').forEach((input) => {
  input.addEventListener("change", () => selectModel(input.value));
});

document.getElementById("generator").addEventListener("change", () => {
  message.textContent = "";
});

document.getElementById("generate").addEventListener("click", generate);
document.getElementById("validate").addEventListener("click", validate);
document.getElementById("schedule").addEventListener("click", buildSchedule);

for (const id of ["vertex-count", "component-count", "min-duration", "max-duration"]) {
  onEnter(id, generate);
}
onEnter("executor-count", buildSchedule);

function onEnter(id, action) {
  document.getElementById(id).addEventListener("keydown", (event) => {
    if (event.key !== "Enter") {
      return;
    }
    event.preventDefault();
    action();
  });
}

function chosenModel() {
  const selected = document.querySelector('input[name="model"]:checked');
  return selected ? selected.value : null;
}

selectModel(chosenModel());
window.addEventListener("pageshow", () => {
  const model = chosenModel();
  if (model && state.model !== model) {
    selectModel(model);
  }
});

function selectModel(model) {
  state.model = model;
  state.graph = null;
  state.parameters = null;
  applyDefaults();
  clearResults();
  roles.forEach((role) => fillSlot(role, model));
  showFields(model);
  message.textContent = "";
}

function fillSlot(role, model) {
  const select = document.getElementById(role);
  select.replaceChildren();
  if (!model) {
    return;
  }
  const teams = catalog[model][role];
  for (const team of teams) {
    const option = document.createElement("option");
    option.value = team;
    option.textContent = team;
    select.append(option);
  }
  if (teams.includes("demo")) {
    select.value = "demo";
  } else if (teams.length > 0) {
    select.value = teams[0];
  }
}

function showFields(model) {
  document.getElementById("structure-field").hidden = model !== "level";
  document.getElementById("transitive-field").hidden = model !== "lexicographic";
  document.getElementById("min-duration-field").hidden = model !== "critical_path";
  document.getElementById("max-duration-field").hidden = model !== "critical_path";
  document.getElementById("executor-field").hidden = model !== "level";
}

function applyDefaults() {
  document.getElementById("vertex-count").value = "6";
  document.getElementById("component-count").value = "1";
  document.getElementById("min-duration").value = "1";
  document.getElementById("max-duration").value = "5";
  document.getElementById("executor-count").value = "2";
  document.getElementById("has-cycle").checked = false;
  document.getElementById("structure").checked = false;
  document.getElementById("transitive").checked = false;
}

function clearResults() {
  state.graph = null;
  document.getElementById("graph-image").removeAttribute("src");
  document.getElementById("report").textContent = "";
  document.getElementById("duration").textContent = "";
  document.getElementById("gantt-image").removeAttribute("src");
}

function clearScheduleView() {
  document.getElementById("report").textContent = "";
  document.getElementById("duration").textContent = "";
  document.getElementById("gantt-image").removeAttribute("src");
}

function parameters() {
  const vertexCount = integerValue("vertex-count");
  const componentCount = integerValue("component-count");
  if (vertexCount === null || componentCount === null) {
    return null;
  }
  const common = {
    vertex_count: vertexCount,
    component_count: componentCount,
    has_cycle: document.getElementById("has-cycle").checked,
  };
  if (state.model === "level") {
    return { ...common, has_structure_violation: document.getElementById("structure").checked };
  }
  if (state.model === "lexicographic") {
    return {
      ...common,
      has_transitive_edges: document.getElementById("transitive").checked,
    };
  }
  const minDuration = integerValue("min-duration");
  const maxDuration = integerValue("max-duration");
  if (minDuration === null || maxDuration === null) {
    return null;
  }
  return { ...common, min_duration: minDuration, max_duration: maxDuration };
}

function integerValue(id) {
  const raw = document.getElementById(id).value.trim();
  if (!/^-?\d+$/.test(raw)) {
    return null;
  }
  return Number(raw);
}

async function generate() {
  const team = document.getElementById("generator").value;
  const values = parameters();
  if (!state.model || !team || !values) {
    message.textContent = "Выберите задачу, генератор и задайте все параметры.";
    return;
  }
  const response = await post("/generate", {
    model: state.model,
    team,
    parameters: values,
  });
  if (!response.ok) {
    clearScheduleView();
    showFailure(response.body, "generator", team);
    return;
  }
  state.graph = response.body.graph;
  state.parameters = values;
  showImage("graph-image", response.body.image);
  clearScheduleView();
  message.textContent = "";
}

async function validate() {
  const team = document.getElementById("validator").value;
  if (!state.model || !team || !state.graph) {
    message.textContent = "Для проверки нужен граф выбранной задачи и валидатор.";
    return;
  }
  const response = await post("/validate", {
    model: state.model,
    team,
    graph: state.graph,
  });
  if (!response.ok) {
    showFailure(response.body, "validator", team);
    return;
  }
  showReport(response.body.report);
  message.textContent = "";
}

async function buildSchedule() {
  const team = document.getElementById("strategy").value;
  if (!state.model || !team || !state.graph) {
    message.textContent = "Для построения нужны граф выбранной задачи и стратегия.";
    return;
  }
  const payload = { model: state.model, team, graph: state.graph };
  if (state.model === "level") {
    const count = integerValue("executor-count");
    if (count === null) {
      message.textContent = "Задайте число исполнителей.";
      return;
    }
    payload.executor_count = count;
  }
  if (state.model === "lexicographic") {
    const validator = document.getElementById("validator").value;
    if (!validator) {
      message.textContent = "Для построения нужен валидатор выбранной задачи.";
      return;
    }
    const checked = await post("/validate", {
      model: state.model,
      team: validator,
      graph: state.graph,
    });
    if (!checked.ok) {
      document.getElementById("duration").textContent = "";
      document.getElementById("gantt-image").removeAttribute("src");
      showFailure(checked.body, "validator", validator);
      return;
    }
    showReport(checked.body.report);
    payload.transitive_edges = checked.body.transitive_edges;
  }
  const response = await post("/schedule", payload);
  if (!response.ok) {
    document.getElementById("duration").textContent = "";
    document.getElementById("gantt-image").removeAttribute("src");
    showFailure(response.body, "strategy", team);
    return;
  }
  document.getElementById("duration").textContent = String(response.body.duration);
  showImage("gantt-image", response.body.image);
  message.textContent = "";
}

async function post(url, payload) {
  const response = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const body = await response.json();
  return { ok: response.ok, status: response.status, body };
}

function showReport(text) {
  document.getElementById("report").textContent = text;
  if (text) {
    document.getElementById("report-details").open = true;
  }
}

function showFailure(body, role, team) {
  if (body.role && body.team) {
    const title = roleTitle[body.role] || body.role;
    message.textContent = `${title} ${body.team} не завершил шаг.`;
    return;
  }
  message.textContent = body.detail || "Шаг не начат.";
}

function showImage(id, image) {
  document.getElementById(id).src = `data:image/png;base64,${image}`;
}
