const API_URL = "http://127.0.0.1:8000";

const loginForm = document.getElementById("loginForm");
const loginBtn = document.getElementById("loginBtn");
const loginMensaje = document.getElementById("loginMensaje");

const params = new URLSearchParams(window.location.search);
if (params.get("registered") === "1") {
  loginMensaje.textContent = "Cuenta creada. Ya puedes iniciar sesión.";
  window.history.replaceState({}, "", "login.html");
}

loginForm.addEventListener("submit", async (event) => {
  // Evita que el formulario recargue la página.
  event.preventDefault();

  const email = document.getElementById("usuario").value.trim();
  const password = document.getElementById("contrasena").value;

  loginMensaje.textContent = "";
  loginBtn.disabled = true;
  loginBtn.textContent = "Iniciando sesión...";

  // Elimina cualquier sesión anterior de esta pestaña.
  sessionStorage.removeItem("access_token");

  try {
    const response = await fetch(`${API_URL}/login`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ email, password }),
    });

    if (!response.ok) {
      window.smartTravelLog?.({
        event_type: "validation_error",
        target: response.status === 401
          ? "login_credentials_rejected"
          : "login_request_failed",
      });
      loginMensaje.textContent =
        response.status === 401
          ? "Correo o contraseña incorrectos."
          : "No se ha podido iniciar sesión. Inténtalo de nuevo.";
      return;
    }

    const data = await response.json();

    if (!data.access_token) {
      loginMensaje.textContent = "El servidor no ha devuelto un token válido.";
      return;
    }

    // Conserva el token durante la sesión de esta pestaña.
    sessionStorage.setItem("access_token", data.access_token);

    // Ajusta esta ruta si tu página principal está en otra carpeta.
    window.location.href = "index.html";
  } catch (error) {
    window.smartTravelLog?.({
      event_type: "client_error",
      target: "login_request",
    });
    loginMensaje.textContent =
      "No se ha podido conectar con el servidor. Comprueba que el backend esté funcionando.";
  } finally {
    loginBtn.disabled = false;
    loginBtn.textContent = "Iniciar sesión";
  }
});