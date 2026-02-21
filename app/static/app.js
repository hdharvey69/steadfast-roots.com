async function loadHealth() {
  const target = document.getElementById("health");
  try {
    const resp = await fetch("/api/health");
    if (!resp.ok) {
      throw new Error(`HTTP ${resp.status}`);
    }
    const data = await resp.json();
    target.textContent = `API status: ${data.status}`;
  } catch (err) {
    target.textContent = `API health check failed: ${err}`;
  }
}

loadHealth();
