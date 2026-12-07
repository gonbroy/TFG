(async function () {
  const API_URL = "http://127.0.0.1:8000";
  let telemetryWarningShown = false;

  function warnTelemetryUnavailable() {
    if (telemetryWarningShown) return;
    telemetryWarningShown = true;
    console.warn("No se pudo enviar el evento de uso al backend.");
  }

  function reportEvent(event) {
    fetch(`${API_URL}/client-events`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        ...event,
        page: window.location.pathname.split("/").pop() || "index.html",
      }),
      keepalive: true,
    })
      .then((response) => {
        if (!response.ok) warnTelemetryUnavailable();
      })
      .catch(warnTelemetryUnavailable);
  }

  window.smartTravelLog = reportEvent;

  function fieldChangeDetails(input) {
    const field =
      input.id ||
      input.name ||
      input.classList[0] ||
      input.tagName.toLowerCase();
    const details = { event_type: "field_change", field };
    const type = (input.type || "").toLowerCase();
    const labelText = input.closest("label")?.textContent || "";
    const sensitive = /password|email|token|card|cvv|cuenta|tarjeta/i.test(
      `${field} ${type} ${labelText}`,
    );

    if (sensitive) return details;

    if (field === "origin" || field === "dest-input") {
      const match = input.value.match(/\(([A-Z]{3})\)/i) ||
        input.value.match(/^([A-Z]{3})$/i);
      if (match) details.value = match[1].toUpperCase();
    } else if (field === "dateOut" || field === "dateBack") {
      if (input.value) details.value = input.value;
    } else if (field === "dateMode") {
      if (input.checked) details.value = input.value;
    } else if (field === "days-input" || field === "budget") {
      if (input.value !== "" && Number.isFinite(Number(input.value))) {
        details.value = Number(input.value);
      }
    } else if (field === "compare-check") {
      details.value = input.checked;
    } else if (field === "flexibleText") {
      details.value = input.value.length;
    }

    return details;
  }

  document.addEventListener("click", (event) => {
    const clickedElement =
      event.target instanceof Element ? event.target : event.target.parentElement;
    const control = clickedElement?.closest(
      "button, a, [role='button'], summary, input[type='submit'], [onclick], .close",
    );
    if (!control) return;

    let target = control.dataset.logAction || control.id;

    if (!target && control.tagName === "A") {
      target = control.getAttribute("href")?.split("/").pop()?.split("?")[0];
    }
    if (!target) {
      target =
        control.classList[0] ||
        control.getAttribute("title") ||
        control.getAttribute("aria-label");
    }
    if (!target) target = control.tagName.toLowerCase();

    reportEvent({ event_type: "click", target });
  });

  document.addEventListener("change", (event) => {
    if (event.target.matches("input, select, textarea")) {
      reportEvent(fieldChangeDetails(event.target));
    }
  });

  document.addEventListener("submit", (event) => {
    reportEvent({
      event_type: "form_submit",
      target: event.target.id || event.target.className || "form",
    });
  });

  window.addEventListener("error", (event) => {
    reportEvent({
      event_type: "client_error",
      target: event.error?.name || "javascript_error",
    });
  });

  window.addEventListener("unhandledrejection", () => {
    reportEvent({ event_type: "client_error", target: "unhandled_rejection" });
  });

  reportEvent({ event_type: "page_view" });

  async function load(id, file) {
    const el = document.getElementById(id);
    if (!el) return;

    try {
      const res = await fetch(file, { cache: "no-store" });
      if (!res.ok) throw new Error(`${file} (HTTP ${res.status})`);

      el.innerHTML = await res.text();
      reportEvent({ event_type: "data_load", target: `${id}.html` });
    } catch (err) {
      console.error(`Error cargando ${id}:`, err);
      reportEvent({ event_type: "client_error", target: `load_${id}` });
      el.innerHTML = `<!-- Error cargando ${id} -->`;
    }
  }

  async function updateSession() {
    const loginLink = document.getElementById("loginLink");
    const userArea = document.getElementById("userArea");
    const userEmail = document.getElementById("userEmail");
    const logoutBtn = document.getElementById("logoutBtn");

    if (!loginLink || !userArea || !userEmail || !logoutBtn) return;

    loginLink.hidden = false;
    userArea.hidden = true;
    userEmail.textContent = "";

    logoutBtn.addEventListener("click", () => {
      sessionStorage.removeItem("access_token");
      window.location.href = "login.html";
    });

    const token = sessionStorage.getItem("access_token");
    if (!token) return;

    try {
      const response = await fetch(`${API_URL}/me`, {
        headers: {
          Authorization: `Bearer ${token}`,
        },
        cache: "no-store",
      });

      if (response.status === 401) {
        // El token ha caducado o ya no es válido.
        sessionStorage.removeItem("access_token");
        return;
      }

      if (!response.ok) {
        throw new Error(`Error comprobando sesión: HTTP ${response.status}`);
      }

      const user = await response.json();

      userEmail.textContent = user.email;
      loginLink.hidden = true;
      userArea.hidden = false;
    } catch (err) {
      // Un fallo de conexión no elimina el token.
      console.error("No se ha podido comprobar la sesión:", err);
      reportEvent({ event_type: "client_error", target: "session_check" });
      loginLink.title = "No se pudo comprobar la sesión. Reintenta al recargar.";
    }
  }

  // Primero insertamos el HTML del encabezado y del pie.
  await Promise.all([
    load("header", "./header.html"),
    load("footer", "./footer.html"),
  ]);

  const year = document.getElementById("year");
  if (year) year.textContent = new Date().getFullYear();

  // Los elementos del encabezado ya existen.
  await updateSession();
})();