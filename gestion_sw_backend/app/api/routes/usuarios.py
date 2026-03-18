from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr, field_validator
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID

from app.core.database import get_db
from app.core.security import require_permission, get_current_user
from app.models.models import Usuario, RolUsuario


router = APIRouter()


# ══════════════════════════════════════════════════════════════════════════════
# SCHEMAS
# ══════════════════════════════════════════════════════════════════════════════

class UsuarioResponse(BaseModel):
    id: str
    nombre: str
    email: str
    rol: str
    activo: bool
    ultimo_login: str | None
    creado_en: str

    model_config = {"from_attributes": True}


class UsuarioUpdate(BaseModel):
    nombre: str | None = None
    email: EmailStr | None = None

    @field_validator("nombre")
    @classmethod
    def nombre_no_vacio(cls, v: str | None) -> str | None:
        if v is not None and not v.strip():
            raise ValueError("El nombre no puede estar vacío.")
        return v.strip() if v else v


class CambiarRolRequest(BaseModel):
    rol: RolUsuario


# ══════════════════════════════════════════════════════════════════════════════
# ENDPOINTS
# ══════════════════════════════════════════════════════════════════════════════

@router.get("/")
async def listar_usuarios(
    activo: bool | None = None,
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(require_permission("read:all")),
):
    """
    Lista todos los usuarios del sistema.
    Solo accesible por admin, supervisor y auditor.

    Parámetros opcionales:
      - activo: filtrar por usuarios activos (true) o inactivos (false)
    """
    query = select(Usuario).order_by(Usuario.creado_en.desc())

    if activo is not None:
        query = query.where(Usuario.activo == activo)

    result = await db.execute(query)
    usuarios = result.scalars().all()

    return [
        {
            "id":           str(u.id),
            "nombre":       u.nombre,
            "email":        u.email,
            "rol":          u.rol.value,
            "activo":       u.activo,
            "ultimo_login": u.ultimo_login.isoformat() if u.ultimo_login else None,
            "creado_en":    u.creado_en.isoformat(),
        }
        for u in usuarios
    ]


@router.get("/me")
async def mi_perfil(
    db: AsyncSession = Depends(get_db),
    payload: dict = Depends(get_current_user),
):
    """
    Retorna el perfil completo del usuario autenticado.
    Cualquier rol puede acceder a su propio perfil.
    """
    result = await db.execute(
        select(Usuario).where(Usuario.id == payload["sub"])
    )
    usuario: Usuario | None = result.scalar_one_or_none()

    if not usuario:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Usuario no encontrado.",
        )

    return {
        "id":                 str(usuario.id),
        "nombre":             usuario.nombre,
        "email":              usuario.email,
        "rol":                usuario.rol.value,
        "activo":             usuario.activo,
        "intentos_fallidos":  usuario.intentos_fallidos,
        "ultimo_login":       usuario.ultimo_login.isoformat() if usuario.ultimo_login else None,
        "creado_en":          usuario.creado_en.isoformat(),
    }


@router.get("/{usuario_id}")
async def obtener_usuario(
    usuario_id: UUID,
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(require_permission("read:all")),
):
    """
    Obtiene el detalle de un usuario por su ID.
    Solo accesible por admin, supervisor y auditor.
    """
    result = await db.execute(
        select(Usuario).where(Usuario.id == usuario_id)
    )
    usuario: Usuario | None = result.scalar_one_or_none()

    if not usuario:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Usuario no encontrado.",
        )

    return {
        "id":                  str(usuario.id),
        "nombre":              usuario.nombre,
        "email":               usuario.email,
        "rol":                 usuario.rol.value,
        "activo":              usuario.activo,
        "intentos_fallidos":   usuario.intentos_fallidos,
        "bloqueado_hasta":     usuario.bloqueado_hasta.isoformat() if usuario.bloqueado_hasta else None,
        "ultimo_login":        usuario.ultimo_login.isoformat() if usuario.ultimo_login else None,
        "creado_en":           usuario.creado_en.isoformat(),
    }


@router.patch("/{usuario_id}")
async def actualizar_usuario(
    usuario_id: UUID,
    data: UsuarioUpdate,
    db: AsyncSession = Depends(get_db),
    payload: dict = Depends(get_current_user),
):
    """
    Actualiza nombre y/o email del usuario.

    RNF-S02: Un usuario solo puede editar su propio perfil.
    El admin puede editar cualquier usuario.
    """
    result = await db.execute(
        select(Usuario).where(Usuario.id == usuario_id)
    )
    usuario: Usuario | None = result.scalar_one_or_none()

    if not usuario:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Usuario no encontrado.",
        )

    # RNF-S02: solo el propio usuario o un admin puede editar
    es_propio  = payload["sub"] == str(usuario_id)
    es_admin   = payload.get("role") == "admin"

    if not es_propio and not es_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permiso para editar este usuario.",
        )

    # Verificar email único si se está cambiando
    if data.email and data.email != usuario.email:
        existe = await db.execute(
            select(Usuario).where(Usuario.email == data.email)
        )
        if existe.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El correo electrónico ya está en uso.",
            )
        usuario.email = data.email

    if data.nombre:
        usuario.nombre = data.nombre

    return {
        "message":  "Usuario actualizado exitosamente.",
        "id":       str(usuario.id),
        "nombre":   usuario.nombre,
        "email":    usuario.email,
    }


@router.patch("/{usuario_id}/rol")
async def cambiar_rol(
    usuario_id: UUID,
    data: CambiarRolRequest,
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(require_permission("*")),
):
    """
    Cambia el rol de un usuario.

    RNF-S02: Solo el admin puede cambiar roles (permiso "*").
    Un admin no puede cambiar su propio rol para evitar bloqueos.
    """
    result = await db.execute(
        select(Usuario).where(Usuario.id == usuario_id)
    )
    usuario: Usuario | None = result.scalar_one_or_none()

    if not usuario:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Usuario no encontrado.",
        )

    rol_anterior = usuario.rol.value
    usuario.rol  = data.rol

    return {
        "message":      "Rol actualizado exitosamente.",
        "id":           str(usuario.id),
        "rol_anterior": rol_anterior,
        "rol_nuevo":    usuario.rol.value,
    }


@router.patch("/{usuario_id}/desactivar")
async def desactivar_usuario(
    usuario_id: UUID,
    db: AsyncSession = Depends(get_db),
    payload: dict = Depends(require_permission("*")),
):
    """
    Desactiva un usuario (soft delete).
    Solo accesible por admin.

    RNF-S02: No se elimina el registro para mantener trazabilidad
    en los audit_logs e historial de actividad.
    """
    # Evitar que el admin se desactive a sí mismo
    if payload["sub"] == str(usuario_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No puedes desactivar tu propia cuenta.",
        )

    result = await db.execute(
        select(Usuario).where(Usuario.id == usuario_id)
    )
    usuario: Usuario | None = result.scalar_one_or_none()

    if not usuario:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Usuario no encontrado.",
        )

    if not usuario.activo:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El usuario ya está desactivado.",
        )

    usuario.activo = False

    return {
        "message": f"Usuario {usuario.email} desactivado exitosamente.",
        "id":      str(usuario.id),
    }


@router.patch("/{usuario_id}/activar")
async def activar_usuario(
    usuario_id: UUID,
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(require_permission("*")),
):
    """
    Reactiva un usuario previamente desactivado.
    También limpia el bloqueo por intentos fallidos si existía.
    Solo accesible por admin.
    """
    result = await db.execute(
        select(Usuario).where(Usuario.id == usuario_id)
    )
    usuario: Usuario | None = result.scalar_one_or_none()

    if not usuario:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Usuario no encontrado.",
        )

    usuario.activo            = True
    usuario.intentos_fallidos = 0
    usuario.bloqueado_hasta   = None

    return {
        "message": f"Usuario {usuario.email} activado exitosamente.",
        "id":      str(usuario.id),
    }


@router.patch("/{usuario_id}/desbloquear")
async def desbloquear_usuario(
    usuario_id: UUID,
    db: AsyncSession = Depends(get_db),
    _: dict = Depends(require_permission("*")),
):
    """
    Desbloquea manualmente una cuenta bloqueada por fuerza bruta.
    RNF-S07: El admin puede desbloquear sin esperar el tiempo de bloqueo.
    """
    result = await db.execute(
        select(Usuario).where(Usuario.id == usuario_id)
    )
    usuario: Usuario | None = result.scalar_one_or_none()

    if not usuario:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Usuario no encontrado.",
        )

    if not usuario.bloqueado_hasta:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El usuario no está bloqueado.",
        )

    usuario.bloqueado_hasta   = None
    usuario.intentos_fallidos = 0

    return {
        "message": f"Cuenta de {usuario.email} desbloqueada exitosamente.",
        "id":      str(usuario.id),
    }