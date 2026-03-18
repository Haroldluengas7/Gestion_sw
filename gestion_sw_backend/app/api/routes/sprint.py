from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, field_validator
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime
from uuid import UUID

from app.core.database import get_db
from app.core.security import require_permission
from app.models.models import (
    EstadoTarea,
    HistoriaUsuario,
    PrioridadTarea,
    Sprint,
    Tarea,
)


router = APIRouter()


# ══════════════════════════════════════════════════════════════════════════════
# SCHEMAS
# ══════════════════════════════════════════════════════════════════════════════

class SprintCreate(BaseModel):
    numero: int
    nombre: str
    objetivo: str | None = None
    fecha_inicio: datetime
    fecha_fin: datetime

    @field_validator("nombre")
    @classmethod
    def nombre_no_vacio(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("El nombre del sprint no puede estar vacío.")
        return v.strip()

    @field_validator("fecha_fin")
    @classmethod
    def fecha_fin_posterior(cls, v: datetime, info) -> datetime:
        fecha_inicio = info.data.get("fecha_inicio")
        if fecha_inicio and v <= fecha_inicio:
            raise ValueError("La fecha de fin debe ser posterior a la fecha de inicio.")
        return v


class SprintUpdate(BaseModel):
    nombre: str | None = None
    objetivo: str | None = None
    fecha_inicio: datetime | None = None
    fecha_fin: datetime | None = None
    activo: bool | None = None


class HistoriaUsuarioCreate(BaseModel):
    sprint_id: UUID
    codigo: str
    titulo: str
    descripcion: str | None = None
    criterios_aceptacion: str | None = None
    puntos: int = 1
    prioridad: PrioridadTarea = PrioridadTarea.media

    @field_validator("puntos")
    @classmethod
    def puntos_positivos(cls, v: int) -> int:
        if v < 1:
            raise ValueError("Los puntos deben ser al menos 1.")
        return v

    @field_validator("codigo")
    @classmethod
    def codigo_formato(cls, v: str) -> str:
        return v.strip().upper()


class HistoriaUsuarioUpdate(BaseModel):
    titulo: str | None = None
    descripcion: str | None = None
    criterios_aceptacion: str | None = None
    puntos: int | None = None
    prioridad: PrioridadTarea | None = None


class TareaCreate(BaseModel):
    sprint_id: UUID
    historia_id: UUID | None = None
    usuario_id: UUID | None = None
    titulo: str
    descripcion: str | None = None
    prioridad: PrioridadTarea = PrioridadTarea.media
    horas_estimadas: float = 0.0

    @field_validator("titulo")
    @classmethod
    def titulo_no_vacio(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("El título de la tarea no puede estar vacío.")
        return v.strip()

    @field_validator("horas_estimadas")
    @classmethod
    def horas_positivas(cls, v: float) -> float:
        if v < 0:
            raise ValueError("Las horas estimadas no pueden ser negativas.")
        return v


class TareaUpdate(BaseModel):
    titulo: str | None = None
    descripcion: str | None = None
    estado: EstadoTarea | None = None
    prioridad: PrioridadTarea | None = None
    usuario_id: UUID | None = None
    horas_estimadas: float | None = None
    horas_reales: float | None = None

    @field_validator("horas_estimadas", "horas_reales")
    @classmethod
    def horas_positivas(cls, v: float | None) -> float | None:
        if v is not None and v < 0:
            raise ValueError("Las horas no pueden ser negativas.")
        return v


# ══════════════════════════════════════════════════════════════════════════════
# HELPERS
# ══════════════════════════════════════════════════════════════════════════════

def sprint_to_dict(s: Sprint) -> dict:
    return {
        "id":           str(s.id),
        "numero":       s.numero,
        "nombre":       s.nombre,
        "objetivo":     s.objetivo,
        "fecha_inicio": s.fecha_inicio.isoformat(),
        "fecha_fin":    s.fecha_fin.isoformat(),
        "activo":       s.activo,
        "creado_en":    s.creado_en.isoformat(),
    }


def historia_to_dict(h: HistoriaUsuario) -> dict:
    return {
        "id":                    str(h.id),
        "sprint_id":             str(h.sprint_id),
        "codigo":                h.codigo,
        "titulo":                h.titulo,
        "descripcion":           h.descripcion,
        "criterios_aceptacion":  h.criterios_aceptacion,
        "puntos":                h.puntos,
        "prioridad":             h.prioridad.value,
        "creado_en":             h.creado_en.isoformat(),
    }


def tarea_to_dict(t: Tarea) -> dict:
    return {
        "id":               str(t.id),
        "sprint_id":        str(t.sprint_id),
        "historia_id":      str(t.historia_id) if t.historia_id else None,
        "usuario_id":       str(t.usuario_id) if t.usuario_id else None,
        "titulo":           t.titulo,
        "descripcion":      t.descripcion,
        "estado":           t.estado.value,
        "prioridad":        t.prioridad.value,
        "horas_estimadas":  t.horas_estimadas,
        "horas_reales":     t.horas_reales,
        "creado_en":        t.creado_en.isoformat(),
        "actualizado_en":   t.actualizado_en.isoformat() if t.actualizado_en else None,
    }


# ══════════════════════════════════════════════════════════════════════════════
# ENDPOINTS — SPRINTS
# ══════════════════════════════════════════════════════════════════════════════

@router.get("/sprints")
async def listar_sprints(
    activo: bool | None = None,
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(require_permission("read:sprint")),
):
    """Lista todos los sprints. Filtra por activo si se indica."""
    query = select(Sprint).order_by(Sprint.numero.desc())

    if activo is not None:
        query = query.where(Sprint.activo == activo)

    result = await db.execute(query)
    return [sprint_to_dict(s) for s in result.scalars().all()]


@router.get("/sprints/{sprint_id}")
async def obtener_sprint(
    sprint_id: UUID,
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(require_permission("read:sprint")),
):
    """Obtiene el detalle de un sprint con sus historias y tareas."""
    result = await db.execute(
        select(Sprint).where(Sprint.id == sprint_id)
    )
    sprint: Sprint | None = result.scalar_one_or_none()

    if not sprint:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Sprint no encontrado.",
        )

    return sprint_to_dict(sprint)


@router.post("/sprints", status_code=status.HTTP_201_CREATED)
async def crear_sprint(
    data: SprintCreate,
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(require_permission("write:sprint")),
):
    """Crea un nuevo sprint."""
    # Verificar número de sprint único
    existe = await db.execute(
        select(Sprint).where(Sprint.numero == data.numero)
    )
    if existe.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Ya existe el Sprint N° {data.numero}.",
        )

    sprint = Sprint(**data.model_dump())
    db.add(sprint)
    await db.flush()

    return {
        "message": "Sprint creado exitosamente.",
        "id":      str(sprint.id),
        "numero":  sprint.numero,
    }


@router.patch("/sprints/{sprint_id}")
async def actualizar_sprint(
    sprint_id: UUID,
    data: SprintUpdate,
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(require_permission("write:sprint")),
):
    """Actualiza los datos de un sprint existente."""
    result = await db.execute(
        select(Sprint).where(Sprint.id == sprint_id)
    )
    sprint: Sprint | None = result.scalar_one_or_none()

    if not sprint:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Sprint no encontrado.",
        )

    for campo, valor in data.model_dump(exclude_none=True).items():
        setattr(sprint, campo, valor)

    return {"message": "Sprint actualizado.", **sprint_to_dict(sprint)}


# ══════════════════════════════════════════════════════════════════════════════
# ENDPOINTS — HISTORIAS DE USUARIO
# ══════════════════════════════════════════════════════════════════════════════

@router.get("/historias")
async def listar_historias(
    sprint_id: UUID | None = None,
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(require_permission("read:sprint")),
):
    """Lista historias de usuario. Filtra por sprint_id si se indica."""
    query = select(HistoriaUsuario).order_by(HistoriaUsuario.creado_en.asc())

    if sprint_id:
        query = query.where(HistoriaUsuario.sprint_id == sprint_id)

    result = await db.execute(query)
    return [historia_to_dict(h) for h in result.scalars().all()]


@router.get("/historias/{historia_id}")
async def obtener_historia(
    historia_id: UUID,
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(require_permission("read:sprint")),
):
    """Obtiene el detalle de una historia de usuario."""
    result = await db.execute(
        select(HistoriaUsuario).where(HistoriaUsuario.id == historia_id)
    )
    historia: HistoriaUsuario | None = result.scalar_one_or_none()

    if not historia:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Historia de usuario no encontrada.",
        )

    return historia_to_dict(historia)


@router.post("/historias", status_code=status.HTTP_201_CREATED)
async def crear_historia(
    data: HistoriaUsuarioCreate,
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(require_permission("write:sprint")),
):
    """
    Crea una nueva historia de usuario asociada a un sprint.
    Verifica que el sprint exista antes de crear la historia.
    """
    sprint = await db.execute(
        select(Sprint).where(Sprint.id == data.sprint_id)
    )
    if not sprint.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Sprint no encontrado.",
        )

    historia = HistoriaUsuario(**data.model_dump())
    db.add(historia)
    await db.flush()

    return {
        "message": "Historia de usuario creada exitosamente.",
        "id":      str(historia.id),
        "codigo":  historia.codigo,
    }


@router.patch("/historias/{historia_id}")
async def actualizar_historia(
    historia_id: UUID,
    data: HistoriaUsuarioUpdate,
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(require_permission("write:sprint")),
):
    """Actualiza una historia de usuario existente."""
    result = await db.execute(
        select(HistoriaUsuario).where(HistoriaUsuario.id == historia_id)
    )
    historia: HistoriaUsuario | None = result.scalar_one_or_none()

    if not historia:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Historia de usuario no encontrada.",
        )

    for campo, valor in data.model_dump(exclude_none=True).items():
        setattr(historia, campo, valor)

    return {"message": "Historia actualizada.", **historia_to_dict(historia)}


@router.delete("/historias/{historia_id}", status_code=status.HTTP_200_OK)
async def eliminar_historia(
    historia_id: UUID,
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(require_permission("*")),
):
    """Elimina una historia de usuario y sus tareas asociadas (cascade)."""
    result = await db.execute(
        select(HistoriaUsuario).where(HistoriaUsuario.id == historia_id)
    )
    historia: HistoriaUsuario | None = result.scalar_one_or_none()

    if not historia:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Historia de usuario no encontrada.",
        )

    await db.delete(historia)

    return {
        "message": f"Historia {historia.codigo} eliminada exitosamente.",
        "id":      str(historia.id),
    }


# ══════════════════════════════════════════════════════════════════════════════
# ENDPOINTS — TAREAS
# ══════════════════════════════════════════════════════════════════════════════

@router.get("/tareas")
async def listar_tareas(
    sprint_id: UUID | None = None,
    historia_id: UUID | None = None,
    estado: EstadoTarea | None = None,
    usuario_id: UUID | None = None,
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(require_permission("read:sprint")),
):
    """
    Lista tareas con filtros opcionales combinables:
      - sprint_id, historia_id, estado, usuario_id
    """
    query = select(Tarea).order_by(Tarea.creado_en.asc())

    if sprint_id:
        query = query.where(Tarea.sprint_id == sprint_id)
    if historia_id:
        query = query.where(Tarea.historia_id == historia_id)
    if estado:
        query = query.where(Tarea.estado == estado)
    if usuario_id:
        query = query.where(Tarea.usuario_id == usuario_id)

    result = await db.execute(query)
    return [tarea_to_dict(t) for t in result.scalars().all()]


@router.get("/tareas/{tarea_id}")
async def obtener_tarea(
    tarea_id: UUID,
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(require_permission("read:sprint")),
):
    """Obtiene el detalle de una tarea por su ID."""
    result = await db.execute(
        select(Tarea).where(Tarea.id == tarea_id)
    )
    tarea: Tarea | None = result.scalar_one_or_none()

    if not tarea:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tarea no encontrada.",
        )

    return tarea_to_dict(tarea)


@router.post("/tareas", status_code=status.HTTP_201_CREATED)
async def crear_tarea(
    data: TareaCreate,
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(require_permission("write:sprint")),
):
    """
    Crea una nueva tarea en el sprint backlog.
    Verifica que el sprint (y la historia si se indica) existan.
    """
    sprint = await db.execute(
        select(Sprint).where(Sprint.id == data.sprint_id)
    )
    if not sprint.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Sprint no encontrado.",
        )

    if data.historia_id:
        historia = await db.execute(
            select(HistoriaUsuario).where(HistoriaUsuario.id == data.historia_id)
        )
        if not historia.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Historia de usuario no encontrada.",
            )

    tarea = Tarea(**data.model_dump())
    db.add(tarea)
    await db.flush()

    return {
        "message": "Tarea creada exitosamente.",
        "id":      str(tarea.id),
        "titulo":  tarea.titulo,
        "estado":  tarea.estado.value,
    }


@router.patch("/tareas/{tarea_id}")
async def actualizar_tarea(
    tarea_id: UUID,
    data: TareaUpdate,
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(require_permission("write:sprint")),
):
    """
    Actualiza una tarea. Permite cambiar estado, asignado,
    horas reales y cualquier otro campo editable.
    Es el endpoint principal del tablero Kanban.
    """
    result = await db.execute(
        select(Tarea).where(Tarea.id == tarea_id)
    )
    tarea: Tarea | None = result.scalar_one_or_none()

    if not tarea:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tarea no encontrada.",
        )

    for campo, valor in data.model_dump(exclude_none=True).items():
        setattr(tarea, campo, valor)

    return {"message": "Tarea actualizada.", **tarea_to_dict(tarea)}


@router.delete("/tareas/{tarea_id}", status_code=status.HTTP_200_OK)
async def eliminar_tarea(
    tarea_id: UUID,
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(require_permission("write:sprint")),
):
    """Elimina una tarea del sprint backlog."""
    result = await db.execute(
        select(Tarea).where(Tarea.id == tarea_id)
    )
    tarea: Tarea | None = result.scalar_one_or_none()

    if not tarea:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tarea no encontrada.",
        )

    await db.delete(tarea)

    return {
        "message": f"Tarea '{tarea.titulo}' eliminada exitosamente.",
        "id":      str(tarea.id),
    }


# ══════════════════════════════════════════════════════════════════════════════
# ENDPOINT — KANBAN
# ══════════════════════════════════════════════════════════════════════════════

@router.get("/kanban/{sprint_id}")
async def kanban_sprint(
    sprint_id: UUID,
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(require_permission("read:sprint")),
):
    """
    Retorna las tareas del sprint agrupadas por estado para el tablero Kanban.

    Estructura de respuesta:
      {
        "sprint": { ... },
        "columnas": {
          "pendiente":   [ tareas ],
          "en_progreso": [ tareas ],
          "completada":  [ tareas ],
          "bloqueada":   [ tareas ]
        },
        "resumen": {
          "total": N,
          "completadas": N,
          "porcentaje_avance": N
        }
      }
    """
    # Verificar que el sprint existe
    result_sprint = await db.execute(
        select(Sprint).where(Sprint.id == sprint_id)
    )
    sprint: Sprint | None = result_sprint.scalar_one_or_none()

    if not sprint:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Sprint no encontrado.",
        )

    # Obtener todas las tareas del sprint
    result_tareas = await db.execute(
        select(Tarea)
        .where(Tarea.sprint_id == sprint_id)
        .order_by(Tarea.prioridad.asc(), Tarea.creado_en.asc())
    )
    tareas = result_tareas.scalars().all()

    # Agrupar por estado
    columnas: dict[str, list] = {
        "pendiente":   [],
        "en_progreso": [],
        "completada":  [],
        "bloqueada":   [],
    }

    total_horas_estimadas = 0.0
    total_horas_reales    = 0.0

    for t in tareas:
        columnas[t.estado.value].append(tarea_to_dict(t))
        total_horas_estimadas += t.horas_estimadas
        total_horas_reales    += t.horas_reales

    total       = len(tareas)
    completadas = len(columnas["completada"])
    porcentaje  = round((completadas / total * 100), 1) if total > 0 else 0.0

    return {
        "sprint":   sprint_to_dict(sprint),
        "columnas": columnas,
        "resumen": {
            "total":               total,
            "pendiente":           len(columnas["pendiente"]),
            "en_progreso":         len(columnas["en_progreso"]),
            "completadas":         completadas,
            "bloqueadas":          len(columnas["bloqueada"]),
            "porcentaje_avance":   porcentaje,
            "horas_estimadas":     total_horas_estimadas,
            "horas_reales":        total_horas_reales,
        },
    }