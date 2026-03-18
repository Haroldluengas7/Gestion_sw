from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime
from uuid import UUID

from app.core.database import get_db
from app.core.security import require_permission
from app.models.models import AuditLog


router = APIRouter()


# ══════════════════════════════════════════════════════════════════════════════
# ENDPOINTS
# ══════════════════════════════════════════════════════════════════════════════

@router.get("/logs")
async def listar_logs(
    usuario_id: UUID | None = None,
    accion: str | None = None,
    entidad: str | None = None,
    fecha_desde: datetime | None = None,
    fecha_hasta: datetime | None = None,
    ip_address: str | None = None,
    limit: int = 100,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(require_permission("read:auditoria")),
):
    """
    RNF-S04 ISO 27001 — Consulta el registro de auditoría.

    Filtros opcionales combinables:
      - usuario_id: filtrar por usuario específico
      - accion:     LOGIN | LOGOUT | CREATE | UPDATE | DELETE | LOGIN_FAILED
      - entidad:    usuarios | riesgos | tareas | sprints | incidentes
      - fecha_desde / fecha_hasta: rango de fechas
      - ip_address: filtrar por IP del cliente
      - limit / offset: paginación

    Solo accesible por admin y auditor (read:auditoria).
    Los registros son inmutables — no existe endpoint de modificación.
    """
    query = select(AuditLog).order_by(AuditLog.creado_en.desc())

    # Aplicar filtros
    filtros = []

    if usuario_id:
        filtros.append(AuditLog.usuario_id == usuario_id)
    if accion:
        filtros.append(AuditLog.accion == accion.upper())
    if entidad:
        filtros.append(AuditLog.entidad == entidad.lower())
    if fecha_desde:
        filtros.append(AuditLog.creado_en >= fecha_desde)
    if fecha_hasta:
        filtros.append(AuditLog.creado_en <= fecha_hasta)
    if ip_address:
        filtros.append(AuditLog.ip_address == ip_address)

    if filtros:
        query = query.where(and_(*filtros))

    # Paginación
    query = query.limit(limit).offset(offset)

    result = await db.execute(query)
    logs = result.scalars().all()

    return [
        {
            "id":           str(log.id),
            "usuario_id":   str(log.usuario_id) if log.usuario_id else None,
            "accion":       log.accion,
            "entidad":      log.entidad,
            "entidad_id":   log.entidad_id,
            "ip_address":   log.ip_address,
            "endpoint":     log.endpoint,
            "status_code":  log.status_code,
            "duration_ms":  log.duration_ms,
            "creado_en":    log.creado_en.isoformat(),
        }
        for log in logs
    ]


@router.get("/logs/{log_id}")
async def obtener_log(
    log_id: UUID,
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(require_permission("read:auditoria")),
):
    """
    Obtiene el detalle completo de un registro de auditoría,
    incluyendo datos_previos y datos_nuevos en formato JSON.
    """
    result = await db.execute(
        select(AuditLog).where(AuditLog.id == log_id)
    )
    log: AuditLog | None = result.scalar_one_or_none()

    if not log:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Registro de auditoría no encontrado.",
        )

    return {
        "id":            str(log.id),
        "usuario_id":    str(log.usuario_id) if log.usuario_id else None,
        "accion":        log.accion,
        "entidad":       log.entidad,
        "entidad_id":    log.entidad_id,
        "datos_previos": log.datos_previos,
        "datos_nuevos":  log.datos_nuevos,
        "ip_address":    log.ip_address,
        "endpoint":      log.endpoint,
        "status_code":   log.status_code,
        "duration_ms":   log.duration_ms,
        "creado_en":     log.creado_en.isoformat(),
    }


@router.get("/resumen")
async def resumen_auditoria(
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(require_permission("read:auditoria")),
):
    """
    Retorna un resumen estadístico del registro de auditoría.
    Útil para el dashboard de seguridad.
    """
    result = await db.execute(select(AuditLog))
    logs = result.scalars().all()

    acciones: dict[str, int] = {}
    entidades: dict[str, int] = {}
    errores = 0
    advertencias = 0

    for log in logs:
        # Conteo por acción
        acciones[log.accion] = acciones.get(log.accion, 0) + 1

        # Conteo por entidad
        if log.entidad:
            entidades[log.entidad] = entidades.get(log.entidad, 0) + 1

        # Conteo por nivel de respuesta
        if log.status_code and log.status_code >= 500:
            errores += 1
        elif log.status_code and log.status_code >= 400:
            advertencias += 1

    return {
        "total_registros":  len(logs),
        "por_accion":       acciones,
        "por_entidad":      entidades,
        "errores_500":      errores,
        "advertencias_400": advertencias,
    }