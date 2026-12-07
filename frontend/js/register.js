const API_URL = "http://127.0.0.1:8000";

const registerForm = document.getElementById("registerForm");
const registerBtn = document.getElementById("registerBtn");
const registerMensaje = document.getElementById("registerMensaje");

registerForm.addEventListener("submit", async (event) => {
  event.preventDefault();

  if (registerBtn.disabled) return;

  const email = document.getElementById("regEmail").value.trim();
  const password = document.getElementById("regPass").value;
  const passwordConfirmation = document.getElementById("regPass2").value;

  registerMensaje.textContent = "";

  if (password.length < 8) {
    window.smartTravelLog?.({
      event_type: "validation_error",
      target: "register_password_too_short",
    });
    registerMensaje.textContent =
      "La contraseña debe tener al menos 8 caracteres.";
    return;
  }

  if (password !== passwordConfirmation) {
    window.smartTravelLog?.({
      event_type: "validation_error",
      target: "register_password_mismatch",
    });
    registerMensaje.textContent = "Las contraseñas no coinciden.";
    return;
  }

  registerBtn.disabled = true;
  registerBtn.textContent = "Creando cuenta...";

  try {
    const response = await fetch(`${API_URL}/register`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ email, password }),
    });

    if (response.status === 201) {
      window.location.href = "login.html?registered=1";
      return;
    }

    window.smartTravelLog?.({
      event_type: "validation_error",
      target: response.status === 409
        ? "register_email_exists"
        : "register_request_failed",
    });

    let detail = "No se ha podido crear la cuenta.";

    try {
      const data = await response.json();
      if (typeof data.detail === "string") {
        detail = data.detail;
      }
    } catch (error) {
      // Conserva el mensaje general si el servidor no devuelve JSON.
    }

    registerMensaje.textContent =
      response.status === 409
        ? "Ya existe una cuenta con este correo."
        : detail;
  } catch (error) {
    window.smartTravelLog?.({
      event_type: "client_error",
      target: "register_request",
    });
    registerMensaje.textContent =
      "No se ha podido conectar con el servidor. Comprueba que el backend esté funcionando.";
  } finally {
    if (!window.location.href.includes("login.html")) {
      registerBtn.disabled = false;
      registerBtn.textContent = "Registrarse";
    }
  }
});
