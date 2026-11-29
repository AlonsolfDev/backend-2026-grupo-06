# Diaporamas de defensa — Entrega III (máximo 15 diapositivas)

Tiempo: 10 minutos de presentación + 5 de preguntas. La persona sorteada opera el computador.

---

## 1. Portada

**Sistema de Reservas de Salas — Grupo 6 — ICINF1108**

- Alonso Lantaño — coordinación, Docker, CI y documentación
- Diego Vásquez — seguridad, API, JWT y reglas de negocio
- Tomás Mardones — dominio, datos, migraciones y diagramas
- Jesús Huentemil — pruebas, cobertura y evidencias

---

## 2. Problema y alcance final

- Problema: reservar salas y equipos sin duplicar horarios ni usar equipos dañados.
- Alcance heredado: 4 entidades, relación 1:N, 31 operaciones de negocio.
- Alcance nuevo: autenticación, recuperación, roles, contenedores, pruebas, CI/CD y despliegue.
- Todo se integra en la misma API; no se eliminaron flujos anteriores.

---

## 3. Retroalimentación aplicada

| Observación | Corrección |
|---|---|
| 18 operaciones, solo 8 funcionan | Entidades completas; 31 operaciones responden |
| Diagrama vacío | Diagramas de datos y de clases en Mermaid |
| Regla no invocada | 5 reglas activas y llamadas desde los casos de uso |
| 500 en texto plano | Handler global y JSON uniforme |
| Evidencia desactualizada | Informe nuevo y 12 capturas |

Estado detallado: `docs/retroalimentacion.md`.

---

## 4. Dominio y reglas

- Entidades: `Usuario`, `Sala`, `Equipamiento`, `Reserva` (más tokens de refresh y recuperación).
- Relación 1:N: una sala tiene varios equipamientos y reservas.
- Reglas activas:
  1. fechas coherentes,
  2. sin solapamiento,
  3. sin equipamiento dañado,
  4. capacidad suficiente,
  5. sala no en mantenimiento.
- Unicidad de correo y validación temporal incluidas.

---

## 5. Arquitectura por capas

- `presentation/`: routers, DTOs, dependencias y seguridad HTTP.
- `application/`: servicios que coordinan cada caso de uso.
- `domain/`: entidades, reglas y errores propios.
- `infrastructure/`: ORM, repositorios, migraciones, seeders, hashing, tokens y correo.
- Flujo: DTO → router → servicio → reglas → repositorio → respuesta JSON.

---

## 6. Contenedores

- `Dockerfile`, `.dockerignore`, `compose.yaml` y `.env.example`.
- Servicios: API (8000), PostgreSQL, Adminer (8080) y Mailpit (8025).
- Volumen persistente: recrear la API no borra los datos.
- Verificado desde copia limpia con `docker compose up --build`.

---

## 7. Autenticación I — registro y login

- Registro con DTO validado; el correo es único.
- Contraseñas guardadas solo como hash **Argon2id** (mínimo 12 caracteres).
- Login con mensajes genéricos ante credenciales incorrectas.
- Bloqueo temporal tras 5 intentos fallidos.
- Perfiles: administrador, docente y estudiante.

---

## 8. Autenticación II — tokens

- Access JWT firmado, HS256, 15 minutos, con `sub`, `exp` y propósito.
- Refresh token opaco, guardado como SHA-256, con rotación.
- Reutilizar un refresh revoca todas las sesiones del usuario.
- `GET /auth/me`, `POST /auth/refresh` y `POST /auth/logout`.
- 401 = sin token o inválido; 403 = identidad válida sin permiso.

---

## 9. Recuperación de contraseña

- JWT exclusivo de recuperación, con `jti` de un solo uso y caducidad de 15 minutos.
- El enlace se entrega por correo (Mailpit) o por JSON en el entorno de prueba.
- Al restablecer: se consume el `jti`, se cambia el hash y se revocan sesiones y enlaces pendientes.
- Demostrado: primer uso 200, segundo uso 401.

---

## 10. Pruebas

- Unitarias: reglas de negocio y política de contraseñas.
- Integración: BD real aislada, unicidad, autenticación y recuperación.
- E2E: 3 escenarios por HTTP contra la API y su BD de prueba.
- **44 pruebas, 90 % de cobertura** (mínimo exigido: 85 %).
- Comando: `pytest --cov=app --cov-report=term-missing`.

---

## 11. Calidad y CI/CD

- Ruff (linter y formato) y pytest bloquean el pipeline si fallan.
- El CI publica la imagen en `ghcr.io/alonsolfdev/backend-2026-grupo-06:latest`.
- `deploy.yml` reinicia la app en Kubero solo si el CI terminó bien.
- Se demostró el fallo controlado: un 401 del token hizo fallar el job antes de corregirlo.

---

## 12. Despliegue en Kubero UCT

- URL: `https://api-kubero.inf.uct.cl`
- Pipeline `backend-2026-grupo-06`, fase `production`, app `api`.
- Addon PostgreSQL conectado; base `postgres`, host `api-postgres`.
- Persistencia verificada: tras reiniciar la API siguen las reservas y los usuarios.
- Reversión documentada en `docs/despliegue-kubero.md`.

---

## 13. Evidencias

- 12 capturas en `tests_manual/capturas_entrega3/`.
- Incluyen 200, 401, 403, 400, correo en Mailpit y tablas en Adminer.
- Tokens y contraseñas tapados con franjas negras.
- Matriz de observaciones con estado resuelta en `docs/retroalimentacion.md`.

---

## 14. Demostración en vivo

1. `POST /auth/login` con `admin@uct.cl` → token.
2. `GET /reservas` y `GET /equipamientos` → 200 con los campos corregidos.
3. `GET /usuarios` sin token → 401; con token de docente → 403.
4. `POST /auth/recuperacion/solicitar` → enlace; segundo uso → 401.
5. Mostrar Swagger (31 operaciones) y la URL de Kubero respondiendo.

---

## 15. Decisiones, limitaciones y preguntas

- Recuperación por JSON en el entorno de prueba: la pauta 5.6 lo admite.
- No se configuró SMTP institucional; Mailpit queda solo en local.
- Kubero entrega `PG*`, por eso el código construye la URL de conexión desde esas variables.
- Cobertura 90 %, no 100 %: ramas de infraestructura sin cubrir.
- Tag `v1.0` identifica el commit evaluado en `main`.
