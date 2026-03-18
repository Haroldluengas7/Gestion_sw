from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, field_validator
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID

from app.core.database import get_db
from app.core.security import require_permission
from app.models.models import EstadoRiesgo, NivelRiesgo, Riesgo


router = APIRouter()


# ══════════════════════════════════════════════════════════════════════════════
# SCHEMAS
# ══════════════════════════════════════════════════════════════════════════════

class RiesgoCreate(BaseModel):
    codigo: str
    nombre: str
    descripcion: str | None = None
    activo_afectado: str | None = None
    amenaza: str
    vulnerabilidad: str
    probabilidad: int
    impacto: int
    control_aplicado: str | None = None
    responsable_id: UUID | None = None

    @field_validator("probabilidad", "impacto")
    @classmethod
    def validar_escala(cls, v: int) -> int:
        if not 1 <= v <= 5:
            raise ValueError("El valor debe estar entre 1 y 5.")
        return v

    @field_validator("codigo")
    @classmethod
    def codigo_formato(cls, v: str) -> str:
        v = v.strip().upper()
        if not v:
            raise ValueError("El código no puede estar vacío.")
        return v


class RiesgoUpdate(BaseModel):
    nombre: str | None = None
    descripcion: str | None = None
    activo_afectado: str | None = None
    amenaza: str | None = None
    vulnerabilidad: str | None = None
    probabilidad: int | None = None
    impacto: int | None = None
    estado: EstadoRiesgo | None = None
    control_aplicado: str | None = None
    responsable_id: UUID | None = None

    @field_validator("probabilidad", "impacto")
    @classmethod
    def validar_escala(cls, v: int | None) -> int | None:
        if v is not None and not 1 <= v <= 5:
            raise ValueError("El valor debe estar entre 1 y 5.")
        return v


# ══════════════════════════════════════════════════════════════════════════════
# HELPERS
# ══════════════════════════════════════════════════════════════════════════════

def calcular_nivel_riesgo(probabilidad: int, impacto: int) -> NivelRiesgo:
    """
    Matriz de riesgo COBIT: Probabilidad × Impacto.

    Escala de puntuación:
      20-25 → Muy Alto
      12-19 → Alto
       6-11 → Medio
        1-5 → Bajo
    """
    score = probabilidad * impacto

    if score >= 20:
        return NivelRiesgo.muy_alto
    if score >= 12:
        return NivelRiesgo.alto
    if score >= 6:
        return NivelRiesgo.medio
    return NivelRiesgo.bajo


def riesgo_to_dict(r: Riesgo) -> dict:
    return {
        "id":               str(r.id),
        "codigo":           r.codigo,
        "nombre":           r.nombre,
        "descripcion":      r.descripcion,
        "activo_afectado":  r.activo_afectado,
        "amenaza":          r.amenaza,
        "vulnerabilidad":   r.vulnerabilidad,
        "probabilidad":     r.probabilidad,
        "impacto":          r.impacto,
        "score":            r.probabilidad * r.impacto,
        "nivel_riesgo":     r.nivel_riesgo.value if r.nivel_riesgo else None,
        "estado":           r.estado.value if r.estado else None,
        "control_aplicado": r.control_aplicado,
        "responsable_id":   str(r.responsable_id) if r.responsable_id else None,
        "creado_en":        r.creado_en.isoformat(),
        "actualizado_en":   r.actualizado_en.isoformat() if r.actualizado_en else None,
    }


# ══════════════════════════════════════════════════════════════════════════════
# ENDPOINTS
# ══════════════════════════════════════════════════════════════════════════════

@router.get("/")
async def listar_riesgos(
    nivel: NivelRiesgo | None = None,
    estado: EstadoRiesgo | None = None,
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(require_permission("read:riesgos")),
):
    """
    Lista todos los riesgos registrados.

    Filtros opcionales:
      - nivel: muy_alto | alto | medio | bajo
      - estado: identificado | en_tratamiento | mitigado | aceptado
    """
    query = select(Riesgo).order_by(Riesgo.creado_en.desc())

    if nivel:
        query = query.where(Riesgo.nivel_riesgo == nivel)
    if estado:
        query = query.where(Riesgo.estado == estado)

    result = await db.execute(query)
    riesgos = result.scalars().all()

    return [riesgo_to_dict(r) for r in riesgos]


@router.get("/matriz")
async def resumen_matriz(
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(require_permission("read:riesgos")),
):
    """
    Retorna el resumen de la matriz de riesgos COBIT.
    Útil para el dashboard y reportes ejecutivos.
    """
    result = await db.execute(select(Riesgo))
    riesgos = result.scalars().all()

    resumen = {
        "muy_alto": 0,
        "alto":     0,
        "medio":    0,
        "bajo":     0,
    }
    por_estado = {
        "identificado":   0,
        "en_tratamiento": 0,
        "mitigado":       0,
        "aceptado":       0,
    }

    for r in riesgos:
        if r.nivel_riesgo:
            resumen[r.nivel_riesgo.value] += 1
        if r.estado:
            por_estado[r.estado.value] += 1

    return {
        "total":      len(riesgos),
        "por_nivel":  resumen,
        "por_estado": por_estado,
    }


@router.get("/{riesgo_id}")
async def obtener_riesgo(
    riesgo_id: UUID,
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(require_permission("read:riesgos")),
):
    """Obtiene el detalle completo de un riesgo por su ID."""
    result = await db.execute(
        select(Riesgo).where(Riesgo.id == riesgo_id)
    )
    riesgo: Riesgo | None = result.scalar_one_or_none()

    if not riesgo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Riesgo no encontrado.",
        )

    return riesgo_to_dict(riesgo)


@router.post("/", status_code=status.HTTP_201_CREATED)
async def crear_riesgo(
    data: RiesgoCreate,
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(require_permission("write:riesgos")),
):
    """
    Registra un nuevo riesgo en el sistema.

    El nivel de riesgo se calcula automáticamente
    aplicando la fórmula COBIT: Probabilidad × Impacto.
    """
    # Verificar código único
    existe = await db.execute(
        select(Riesgo).where(Riesgo.codigo == data.codigo)
    )
    if existe.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Ya existe un riesgo con el código '{data.codigo}'.",
        )

    nivel = calcular_nivel_riesgo(data.probabilidad, data.impacto)

    riesgo = Riesgo(
        **data.model_dump(),
        nivel_riesgo=nivel,
    )
    db.add(riesgo)
    await db.flush()

    return {
        "message":     "Riesgo registrado exitosamente.",
        "id":          str(riesgo.id),
        "codigo":      riesgo.codigo,
        "nivel_riesgo": nivel.value,
        "score":       data.probabilidad * data.impacto,
    }


@router.put("/{riesgo_id}")
async def actualizar_riesgo(
    riesgo_id: UUID,
    data: RiesgoUpdate,
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(require_permission("write:riesgos")),
):
    """
    Actualiza los datos de un riesgo existente.

    Si se modifican probabilidad o impacto, el nivel de riesgo
    se recalcula automáticamente con la fórmula COBIT.
    """
    result = await db.execute(
        select(Riesgo).where(Riesgo.id == riesgo_id)
    )
    riesgo: Riesgo | None = result.scalar_one_or_none()

    if not riesgo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Riesgo no encontrado.",
        )

    # Aplicar solo los campos enviados
    campos = data.model_dump(exclude_none=True)
    for campo, valor in campos.items():
        setattr(riesgo, campo, valor)

    # Recalcular nivel si cambió probabilidad o impacto
    if data.probabilidad is not None or data.impacto is not None:
        riesgo.nivel_riesgo = calcular_nivel_riesgo(
            riesgo.probabilidad,
            riesgo.impacto,
        )

    return {
        "message":      "Riesgo actualizado exitosamente.",
        "id":           str(riesgo.id),
        "nivel_riesgo": riesgo.nivel_riesgo.value,
        "score":        riesgo.probabilidad * riesgo.impacto,
    }


@router.delete("/{riesgo_id}", status_code=status.HTTP_200_OK)
async def eliminar_riesgo(
    riesgo_id: UUID,
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(require_permission("*")),
):
    """
    Elimina un riesgo del sistema.
    Solo accesible por admin.

    Nota: considerar cambiar a soft delete en producción
    para mantener trazabilidad histórica.
    """
    result = await db.execute(
        select(Riesgo).where(Riesgo.id == riesgo_id)
    )
    riesgo: Riesgo | None = result.scalar_one_or_none()

    if not riesgo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Riesgo no encontrado.",
        )

    await db.delete(riesgo)

    return {
        "message": f"Riesgo {riesgo.codigo} eliminado exitosamente.",
        "id":      str(riesgo.id),
    }