

# Registro de actividad y diagnóstico

Al iniciar la API, Smart Travel Planner guarda los logs en `logs/app.log`, en la
raíz del repositorio. También los muestra en la terminal. El fichero rota al
llegar a 5 MB y conserva hasta tres copias anteriores.

Los logs incluyen:

- Peticiones HTTP: método, ruta, código de respuesta, duración e identificador
  de petición.
- Eventos de la interfaz: páginas visitadas, controles pulsados, recursos
  cargados, formularios enviados y cambios de campos.
- Flujo de autenticación: registro e inicio de sesión aceptados o rechazados.
- Operaciones de rutas, aeropuertos y vuelos.
- Consultas SQL y duración, sin registrar parámetros de consulta.
- Errores de navegador, peticiones y base de datos.

Por privacidad, no se registran contraseñas, hashes, tokens, correos, datos de
pago, cuerpos HTTP ni valores SQL enlazados. En las búsquedas se registran los
códigos de aeropuerto, fechas, presupuesto, modo de fechas y días mínimos; el
texto libre de fechas flexibles solo se registra como presente/vacío. Estos
datos describen preferencias de viaje: antes de desplegar para usuarios reales,
hay que informarles de esta recogida y definir retención y acceso a los logs.

Los logs generados están excluidos de Git mediante `.gitignore`.

## Conexiones temporales en las rutas

Para cada orden de destinos, el optimizador compara vuelos alternativos y solo
considera viable una conexión cuando la salida del siguiente vuelo es igual o
posterior a la llegada del anterior. Entre los itinerarios viables selecciona
el de menor coste. La estancia mínima, el presupuesto y las plazas disponibles
todavía no forman parte de esta validación.

La regresión que prueba una conexión barata pero imposible y otra válida se
ejecuta con `python -m unittest backend.tests.test_route_timing -v`. Usa una
base SQLite en memoria, por lo que no modifica la base de datos del proyecto.
