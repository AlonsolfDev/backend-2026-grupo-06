# Despliegue en Kubero UCT

## Aplicación desplegada

| Dato | Valor |
|---|---|
| URL pública | `https://api-kubero.inf.uct.cl` |
| Pipeline | `backend-2026-grupo-06` |
| Fase | `production` (cluster `inClusterContext`) |
| Aplicación | `api` |
| Dominio FQDN | `inf.uct.cl` |
| Imagen | `ghcr.io/alonsolfdev/backend-2026-grupo-06:latest` |
| Estrategia | Docker (Kubero descarga la imagen publicada por GitHub Actions) |
| Puerto del contenedor | `8000` |
| Revisión desplegada | Commit vigente de `main`; se fija en el tag `v1.0` al cerrar la entrega |

## Base de datos y persistencia

- Addon: **PostgreSQL**, creado desde la app `api`.
- Host interno: `api-postgres`.
- Base de datos creada por el addon: `postgres`.
- `DATABASE_URL` configurada como:

```text
postgresql+psycopg://postgres:***@api-postgres:5432/postgres
```

- El valor real de la contraseña se guarda como variable de entorno en Kubero y como
  secreto del addon; **no aparece en el repositorio ni en las evidencias**.
- Volumen persistente de 8 Gi. Se verificó que los datos sobreviven al reinicio
  de la API: después de reiniciar, `/reservas` devolvió las 2 reservas y
  `/equipamientos` los 2 equipos.
- Las migraciones se aplican al arrancar el contenedor con
  `alembic upgrade head`, seguidas del seeder idempotente.

## Variables de entorno (sin valores sensibles)

| Variable | Uso |
|---|---|
| `SECRET_KEY` | Firma de JWT. Secreto de la plataforma, no se publica |
| `ENTORNO` | `produccion` |
| `CORS_ORIGINS` | `https://api-kubero.inf.uct.cl` |
| `BASE_URL` | `https://api-kubero.inf.uct.cl` |
| `EXPONER_ENLACE_RECUPERACION` | `true` (entorno de demostración controlado; la pauta 5.6 admite enlace por JSON) |
| `DATABASE_URL` | Conexión al addon. Secreto de la plataforma, no se publica |

## CI/CD

1. `ci.yml` ejecuta Ruff, formato y pruebas con cobertura mínima del 85 %.
2. Si todo pasa, publica la imagen en ghcr.io con el tag `latest`.
3. `deploy.yml` se dispara con `workflow_run` cuando el CI termina correctamente
   en `main` y llama a:

```text
GET https://kubero.inf.uct.cl/api/apps/backend-2026-grupo-06/production/api/restart
Authorization: Bearer ${KUBERO_TOKEN}
```

4. `KUBERO_TOKEN` es un secreto del repositorio. El workflow usa `curl -fsS`,
   de modo que cualquier respuesta 4xx/5xx falla el job y bloquea la promoción.

## Comprobación de salud y evidencias

- `GET /` → 200 con:

```json
{"servicio":"reservas-uct","version":"1.0.0","estado":"operativo"}
```

- `GET /docs` y `GET /openapi.json` → 200.
- `POST /auth/login` con `admin@uct.cl` → 200, `expires_in` 900.
- `GET /auth/me` con el token → 200.
- `GET /reservas` → 200 (2 reservas) y `GET /equipamientos` → 200 (2 equipos).
- Los registros de la app se consultan en la pestaña **Registros** de Kubero y
  no contienen contraseñas ni tokens.

## Reversión

1. Identificar el commit o tag de la versión anterior compatible (por ejemplo,
   `v1.0` una vez creado).
2. En Kubero: **ACCIONES → Reiniciar/Redeploy** usando esa revisión, o ajustar el
   tag de la imagen a una versión publicada anteriormente en ghcr.io.
3. No borrar ni recargar la base de datos: las migraciones son acumulativas y
   el seeder es idempotente.
4. Si una migración nueva no es reversible, restaurar primero el código y
   documentar el cambio de esquema antes de tocar los datos.

## Limitaciones

- La recuperación entrega el enlace en la respuesta JSON porque no se configuró
  un SMTP institucional; la pauta 5.6 lo permite para entornos de prueba.
- No se exponen credenciales reales en capturas ni en el repositorio.
- Si la plataforma presentara una incidencia, se documenta según 5.9 con la
  evidencia local y el aviso oportuno al docente.
