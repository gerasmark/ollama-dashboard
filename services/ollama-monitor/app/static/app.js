const numberFormatter = new Intl.NumberFormat("en-US", {
  maximumFractionDigits: 1,
});

const bytesFormatter = new Intl.NumberFormat("en-US", {
  maximumFractionDigits: 2,
});

function formatBytes(value) {
  const bytes = Number(value || 0);
  if (bytes <= 0) {
    return "0 B";
  }
  const units = ["B", "KB", "MB", "GB", "TB"];
  const power = Math.min(Math.floor(Math.log(bytes) / Math.log(1024)), units.length - 1);
  const scaled = bytes / 1024 ** power;
  return `${bytesFormatter.format(scaled)} ${units[power]}`;
}

function formatTimestamp(value) {
  if (!value) {
    return "Never";
  }
  return new Date(value * 1000).toLocaleString();
}

function setStatus(up) {
  const status = document.getElementById("status-pill");
  status.className = `status-pill ${up ? "healthy" : "failed"}`;
  status.textContent = up ? "Reachable" : "Unavailable";
}

function renderRunningModels(models) {
  const body = document.getElementById("running-models-body");
  if (!models.length) {
    body.innerHTML = '<tr><td colspan="4" class="empty-cell">No models are currently loaded.</td></tr>';
    return;
  }
  body.innerHTML = models
    .map(
      (model) => `
        <tr>
          <td>${model.model}</td>
          <td>${formatBytes(model.vram_bytes)}</td>
          <td>${formatBytes(model.size_bytes)}</td>
          <td>${model.expires_at || "n/a"}</td>
        </tr>
      `,
    )
    .join("");
}

function renderInstalledModels(models) {
  const body = document.getElementById("installed-models-body");
  if (!models.length) {
    body.innerHTML = '<tr><td colspan="4" class="empty-cell">No installed models were returned by Ollama.</td></tr>';
    return;
  }
  body.innerHTML = models
    .map(
      (model) => `
        <tr>
          <td>${model.model}</td>
          <td>${formatBytes(model.size_bytes)}</td>
          <td>${model.family}</td>
          <td>${model.quantization}</td>
        </tr>
      `,
    )
    .join("");
}

async function refreshSummary() {
  const response = await fetch("/api/monitor/summary", { cache: "no-store" });
  if (!response.ok) {
    throw new Error(`Summary request failed with status ${response.status}`);
  }

  const summary = await response.json();
  setStatus(summary.up);
  document.getElementById("running-count").textContent = numberFormatter.format(summary.running_models_count);
  document.getElementById("installed-count").textContent = numberFormatter.format(summary.installed_models_count);
  document.getElementById("last-poll").textContent = formatTimestamp(summary.last_poll_timestamp);
  document.getElementById("ollama-url").textContent = summary.ollama_base_url;
  document.getElementById("grafana-link").href = summary.grafana_url;
  document.getElementById("prometheus-link").href = summary.prometheus_url;
  document.getElementById("health-note").textContent = summary.up
    ? "State polling is healthy. Route clients through this gateway to populate request metrics."
    : `Ollama is unreachable. ${summary.last_error || "Check OLLAMA_BASE_URL and network routing."}`;

  renderRunningModels(summary.running_models);
  renderInstalledModels(summary.installed_models);
}

async function boot() {
  try {
    await refreshSummary();
  } catch (error) {
    setStatus(false);
    document.getElementById("health-note").textContent = error.message;
  }

  window.setInterval(async () => {
    try {
      await refreshSummary();
    } catch (error) {
      setStatus(false);
      document.getElementById("health-note").textContent = error.message;
    }
  }, 10000);
}

boot();

