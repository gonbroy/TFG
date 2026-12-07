(async function () {
  const API_URL = "http://127.0.0.1:8000";

  async function load(id, file) {
    const el = document.getElementById(id);
    if (!el) return;

    try {
      const res = await fetch(file, { cache: "no-store" });
      if (!res.ok) throw new Error(`${file} (HTTP ${res.status})`);

      el.innerHTML = await res.text();
    } catch (err) {
      console.error(`Error cargando ${id}:`, err);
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