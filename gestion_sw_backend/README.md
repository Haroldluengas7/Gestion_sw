# Sistema de Gestión SW — FastAPI + Angular + PostgreSQL
### Alineado a ISO 27001 · ITIL · COBIT · Scrum · ISO 29119

---

## Stack Tecnológico

| Capa       | Tecnología              |
|------------|-------------------------|
| Frontend   | Angular 17 (SPA)        |
| Backend    | Python 3.12 + FastAPI   |
| ORM        | SQLAlchemy 2 + Alembic  |
| Base datos | PostgreSQL 16           |
| Auth       | JWT (python-jose)       |
| Cifrado    | bcrypt (passlib)        |
| Deploy     | Docker + Docker Compose |

---

## Inicio rápido

```bash
# 1. Clonar y levantar todo el stack
docker-compose up --build

# 2. API disponible en
http://localhost:8000/api/docs   # Swagger UI
http://localhost:4200            # Angular Frontend
```

---

## 7 Controles ISO 27001 Implementados

| Control | Descripción | Implementación |
|---------|-------------|----------------|
| RNF-S01 | Autenticación segura | bcrypt + JWT + política 10 chars |
| RNF-S02 | Control acceso RBAC | 5 roles: admin, supervisor, developer, auditor, viewer |
| RNF-S03 | Cifrado información | HTTPS/TLS + campos sensibles en BD |
| RNF-S04 | Registro auditoría | AuditMiddleware → tabla audit_logs |
| RNF-S05 | Gestión sesiones | Timeout 15 min + invalidación JWT |
| RNF-S06 | Copias de seguridad | Backup diario PostgreSQL automático |
| RNF-S07 | Protección ataques | Rate limiter + bloqueo 5 intentos |

---

## Estructura del Proyecto

```
backend/
  app/
    main.py              ← App FastAPI + middlewares
    core/
      config.py          ← Settings (env vars)
      database.py        ← SQLAlchemy async engine
      security.py        ← JWT + bcrypt + RBAC
    middleware/
      audit.py           ← RNF-S04 Audit logging
      rate_limiter.py    ← RNF-S07 Brute force protection
    models/
      models.py          ← Todos los modelos SQLAlchemy
    api/routes/
      auth.py            ← Login, Register, Refresh
      usuarios.py        ← CRUD usuarios + roles
      riesgos.py         ← Gestión riesgos COBIT
      sprint.py          ← Sprint Backlog + Kanban
      auditoria.py       ← Consulta audit logs
      incidentes.py      ← Gestión incidentes ITIL
```

---

## Módulos del Sistema

### 1. Autenticación (HU-001 a HU-005)
- POST /api/auth/register
- POST /api/auth/login
- POST /api/auth/refresh

### 2. Gestión de Riesgos COBIT (HU-006)
- GET/POST /api/riesgos/
- PUT /api/riesgos/{id}
- GET /api/riesgos/matriz  ← Resumen niveles

### 3. Sprint Backlog Scrum (HU-007)
- GET/POST /api/sprint/sprints
- GET/POST /api/sprint/historias
- GET/POST/PATCH /api/sprint/tareas
- GET /api/sprint/kanban/{sprint_id}

### 4. Auditoría e Incidentes ITIL (HU-008)
- GET /api/auditoria/logs
- GET/POST/PATCH /api/incidentes/

---

## Diagramas UML incluidos
- Diagrama de despliegue
- Diagrama de casos de uso (12 UC)
- Diagrama de datos (6 tablas)

---

## Variables de entorno (.env)

```env
DATABASE_URL=postgresql+asyncpg://admin:password@localhost:5432/gestion_sw
SECRET_KEY=cambia-esta-clave-en-produccion-min-32-chars
ENVIRONMENT=development
MAX_LOGIN_ATTEMPTS=5
LOCKOUT_MINUTES=30
SESSION_TIMEOUT_MINUTES=15
```
