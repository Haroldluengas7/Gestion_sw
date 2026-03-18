from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, field_validator
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import get_current_user, require_permission
from app.models.models import EstadoIncidente, Incidente, PrioridadTarea


router = APIRouter()


# ══════════════════════════════════════════════════════════════════════════════
# SCHEMAS
# ══════════════════════════════════════════════════════════════════════════════

class IncidenteCreate(BaseModel):
    codigo: str
    titulo: str
    descripcion: str | None = None
    categoria: str | None = None
    prioridad: PrioridadTarea = PrioridadTarea.media

    @field_validator("codigo")
    @classmethod
    def codigo_formato(cls, v: str) -> str:
        return v.strip().upper()

    @field_validator("titulo")
    @classmethod
    def titulo_no_vacio(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("El título no puede estar vacío.")
        return v.strip()

    @field_validator("categoria")
    @classmethod
    def categoria_valida(cls, v: str | None) -> str | None:
        categorias_validas = {
            "Seguridad", "Hardware", "Software", "Red", "Acceso", "Otro"
        }
        if v and v not in categorias_validas:
            raise ValueError(
                f"Categoría inválida. Opciones: {', '.join(categorias_validas)}"
            )
        return v


class IncidenteUpdate(BaseModel):
    titulo: str | None = None
    descripcion: str | None = None
    categoria: str | None = None
    prioridad: PrioridadTarea | None = None
    estado: EstadoIncidente | None = None
    asignado_a: UUID | None = None
    resolucion: str | None = None


# ══════════════════════════════════════════════════════════════════════════════
# HELPERS
# ══════════════════════════════════════════════════════════════════════════════

def incidente_to_dict(i: Incidente) -> dict:
    return {
        "id":             str(i.id),
        "codigo":         i.codigo,
        "titulo":         i.titulo,
        "descripcion":    i.descripcion,
        "categoria":      i.categoria,
        "prioridad":      i.prioridad.value,
        "estado":         i.estado.value,
        "reportado_por":  str(i.reportado_por),
        "asignado_a":     str(i.asignado_a) if i.asignado_a else None,
        "resolucion":     i.resolucion,
        "creado_en":      i.creado_en.isoformat(),
        "resuelto_en":    i.resuelto_en.isoformat() if i.resuelto_en else None,
        "tiempo_resolucion_horas": (
            round(
                (i.resuelto_en - i.creado_en).total_seconds() / 3600, 2
            )
            if i.resuelto_en else None
        ),
    }


# ══════════════════════════════════════════════════════════════════════════════
# ENDPOINTS
# ══════════════════════════════════════════════════════════════════════════════

@router.get("/")
async def listar_incidentes(
    estado: EstadoIncidente | None = None,
    prioridad: PrioridadTarea | None = None,
    categoria: str | None = None,
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(require_permission("read:all")),
):
    """
    Lista todos los incidentes ITIL registrados.

    Filtros opcionales:
      - estado:    abierto | en_proceso | resuelto | cerrado
      - prioridad: alta | media | baja
      - categoria: Seguridad | Hardware | Software | Red | Acceso | Otro
    """
    query = select(Incidente).order_by(Incidente.creado_en.desc())

    if estado:
        query = query.where(Incidente.estado == estado)
    if prioridad:
        query = query.where(Incidente.prioridad == prioridad)
    if categoria:
        query = query.where(Incidente.categoria == categoria)

    result = await db.execute(query)
    return [incidente_to_dict(i) for i in result.scalars().all()]


@router.get("/resumen")
async def resumen_incidentes(
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(require_permission("read:all")),
):
    """
    Resumen estadístico de incidentes ITIL.
    Incluye tiempos promedio de resolución por prioridad.
    """
    result = await db.execute(select(Incidente))
    incidentes = result.scalars().all()

    por_estado: dict[str, int] = {}
    por_prioridad: dict[str, int] = {}
    por_categoria: dict[str, int] = {}
    tiempos_resolucion: list[float] = []

    for inc in incidentes:
        por_estado[inc.estado.value]       = por_estado.get(inc.estado.value, 0) + 1
        por_prioridad[inc.prioridad.value] = por_prioridad.get(inc.prioridad.value, 0) + 1

        if inc.categoria:
            por_categoria[inc.categoria] = por_categoria.get(inc.categoria, 0) + 1

        if inc.resuelto_en:
            horas = (inc.resuelto_en - inc.creado_en).total_seconds() / 3600
            tiempos_resolucion.append(horas)

    tiempo_promedio = (
        round(sum(tiempos_resolucion) / len(tiempos_resolucion), 2)
        if tiempos_resolucion else None
    )

    return {
        "total":                     len(incidentes),
        "por_estado":                por_estado,
        "por_prioridad":             por_prioridad,
        "por_categoria":             por_categoria,
        "tiempo_promedio_resolucion_horas": tiempo_promedio,
    }


@router.get("/{incidente_id}")
async def obtener_incidente(
    incidente_id: UUID,
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(require_permission("read:all")),
):
    """Obtiene el detalle completo de un incidente por su ID."""
    result = await db.execute(
        select(Incidente).where(Incidente.id == incidente_id)
    )
    incidente: Incidente | None = result.scalar_one_or_none()

    if not incidente:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incidente no encontrado.",
        )

    return incidente_to_dict(incidente)


@router.post("/", status_code=status.HTTP_201_CREATED)
async def crear_incidente(
    data: IncidenteCreate,
    db: AsyncSession = Depends(get_db),
    payload: dict = Depends(get_current_user),
):
    """
    Registra un nuevo incidente ITIL.
    Cualquier usuario autenticado puede reportar un incidente.
    El campo reportado_por se toma automáticamente del token JWT.
    """
    # Verificar código único
    existe = await db.execute(
        select(Incidente).where(Incidente.codigo == data.codigo)
    )
    if existe.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Ya existe un incidente con el código '{data.codigo}'.",
        )

    incidente = Incidente(
        **data.model_dump(),
        reportado_por=payload["sub"],
    )
    db.add(incidente)
    await db.flush()

    return {
        "message":  "Incidente registrado exitosamente.",
        "id":       str(incidente.id),
        "codigo":   incidente.codigo,
        "estado":   incidente.estado.value,
    }


@router.patch("/{incidente_id}")
async def actualizar_incidente(
    incidente_id: UUID,
    data: IncidenteUpdate,
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(require_permission("write:riesgos")),
):
    """
    Actualiza un incidente existente.

    Flujo ITIL de estados:
      abierto → en_proceso → resuelto → cerrado

    Cuando el estado cambia a 'resuelto', se registra automáticamente
    la fecha y hora de resolución para calcular el tiempo de atención.
    """
    result = await db.execute(
        select(Incidente).where(Incidente.id == incidente_id)
    )
    incidente: Incidente | None = result.scalar_one_or_none()

    if not incidente:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incidente no encontrado.",
        )

    # Aplicar cambios
    for campo, valor in data.model_dump(exclude_none=True).items():
        setattr(incidente, campo, valor)

    # RNF-S04 / ITIL: registrar fecha de resolución automáticamente
    if data.estado == EstadoIncidente.resuelto and not incidente.resuelto_en:
        incidente.resuelto_en = datetime.now(timezone.utc)

    # Si se reabre un incidente resuelto, limpiar la fecha
    if data.estado in (EstadoIncidente.abierto, EstadoIncidente.en_proceso):
        incidente.resuelto_en = None

    return {
        "message": "Incidente actualizado exitosamente.",
        **incidente_to_dict(incidente),
    }


@router.delete("/{incidente_id}", status_code=status.HTTP_200_OK)
async def eliminar_incidente(
    incidente_id: UUID,
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(require_permission("*")),
):
    """
    Elimina un incidente. Solo accesible por admin.
    En producción considerar soft delete para mantener trazabilidad ITIL.
    """
    result = await db.execute(
        select(Incidente).where(Incidente.id == incidente_id)
    )
    incidente: Incidente | None = result.scalar_one_or_none()

    if not incidente:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incidente no encontrado.",
        )

    await db.delete(incidente)

    return {
        "message": f"Incidente {incidente.codigo} eliminado exitosamente.",
        "id":      str(incidente.id),
    }