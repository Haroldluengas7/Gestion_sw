from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel, EmailStr, field_validator
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    get_current_user,
    hash_password,
    validate_password_policy,
    verify_password,
)
from app.models.models import RolUsuario, Usuario


router = APIRouter()


# ══════════════════════════════════════════════════════════════════════════════
# SCHEMAS
# ══════════════════════════════════════════════════════════════════════════════

class RegisterRequest(BaseModel):
    nombre: str
    email: EmailStr
    password: str
    rol: RolUsuario = RolUsuario.viewer

    @field_validator("nombre")
    @classmethod
    def nombre_no_vacio(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("El nombre no puede estar vacío.")
        return v.strip()


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    rol: str
    nombre: str
    user_id: str


class RefreshRequest(BaseModel):
    refresh_token: str


class ChangePasswordRequest(BaseModel):
    password_actual: str
    password_nuevo: str

    @field_validator("password_nuevo")
    @classmethod
    def validar_nueva_password(cls, v: str) -> str:
        if not validate_password_policy(v):
            raise ValueError(
                "La nueva contraseña debe tener mínimo 10 caracteres, "
                "una mayúscula, un número y un carácter especial."
            )
        return v


# ══════════════════════════════════════════════════════════════════════════════
# ENDPOINTS
# ══════════════════════════════════════════════════════════════════════════════

@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(
    data: RegisterRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Registra un nuevo usuario en el sistema.

    RNF-S01: Valida la política de contraseñas antes de crear el usuario.
    La contraseña se almacena como hash bcrypt, nunca en texto plano.
    """
    # RNF-S01: Validar política de contraseñas
    if not validate_password_policy(data.password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "La contraseña no cumple la política de seguridad. "
                "Debe tener mínimo 10 caracteres, una mayúscula, "
                "un número y un carácter especial."
            ),
        )

    # Verificar que el email no esté registrado
    result = await db.execute(
        select(Usuario).where(Usuario.email == data.email)
    )
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Ya existe una cuenta con este correo electrónico.",
        )

    # Crear usuario con contraseña hasheada
    usuario = Usuario(
        nombre=data.nombre,
        email=data.email,
        password_hash=hash_password(data.password),
        rol=data.rol,
    )
    db.add(usuario)
    await db.flush()

    return {
        "message": "Usuario registrado exitosamente.",
        "id": str(usuario.id),
        "email": usuario.email,
        "rol": usuario.rol.value,
    }


@router.post("/login", response_model=TokenResponse)
async def login(
    request: Request,
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db),
):
    """
    Autentica al usuario y retorna los tokens JWT.

    RNF-S01: Verifica credenciales con bcrypt.
    RNF-S07: Controla intentos fallidos y bloquea la cuenta si se supera el límite.
    RNF-S05: El access token expira según SESSION_TIMEOUT_MINUTES.
    """
    # Buscar usuario por email
    result = await db.execute(
        select(Usuario).where(Usuario.email == form_data.username)
    )
    usuario: Usuario | None = result.scalar_one_or_none()

    # ── RNF-S07: Verificar si la cuenta está bloqueada ────────────────────────
    if usuario and usuario.bloqueado_hasta:
        if datetime.now(timezone.utc) < usuario.bloqueado_hasta:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=(
                    "Cuenta bloqueada temporalmente por múltiples intentos fallidos. "
                    "Contacta al administrador o intenta más tarde."
                ),
            )
        # Bloqueo expirado — resetear
        usuario.bloqueado_hasta = None
        usuario.intentos_fallidos = 0

    # ── Verificar credenciales ────────────────────────────────────────────────
    credenciales_invalidas = (
        usuario is None
        or not verify_password(form_data.password, usuario.password_hash)
    )

    if credenciales_invalidas:
        # RNF-S07: Registrar intento fallido si el usuario existe
        if usuario:
            usuario.intentos_fallidos += 1

            if usuario.intentos_fallidos >= settings.MAX_LOGIN_ATTEMPTS:
                from datetime import timedelta
                usuario.bloqueado_hasta = datetime.now(timezone.utc) + timedelta(
                    minutes=settings.LOCKOUT_MINUTES
                )
                print(
                    f"[SECURITY] Cuenta {usuario.email} bloqueada tras "
                    f"{usuario.intentos_fallidos} intentos fallidos."
                )

            await db.commit()

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Correo electrónico o contraseña incorrectos.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # ── Verificar que el usuario esté activo ──────────────────────────────────
    if not usuario.activo:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tu cuenta está desactivada. Contacta al administrador.",
        )

    # ── Login exitoso — resetear contadores y registrar acceso ───────────────
    usuario.intentos_fallidos = 0
    usuario.bloqueado_hasta   = None
    usuario.ultimo_login      = datetime.now(timezone.utc)

    # Inyectar user_id en el estado del request para el AuditMiddleware
    request.state.user_id = str(usuario.id)

    # Generar tokens
    payload = {
        "sub":   str(usuario.id),
        "email": usuario.email,
        "role":  usuario.rol.value,
    }

    return TokenResponse(
        access_token=create_access_token(payload),
        refresh_token=create_refresh_token(payload),
        rol=usuario.rol.value,
        nombre=usuario.nombre,
        user_id=str(usuario.id),
    )


@router.post("/refresh", response_model=TokenResponse)
async def refresh_token(
    data: RefreshRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Genera un nuevo access token usando el refresh token.

    RNF-S05: Permite renovar la sesión sin volver a pedir credenciales,
    siempre que el refresh token sea válido y el usuario siga activo.
    """
    payload = decode_token(data.refresh_token)

    if payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="El token proporcionado no es un refresh token.",
        )

    result = await db.execute(
        select(Usuario).where(Usuario.id == payload["sub"])
    )
    usuario: Usuario | None = result.scalar_one_or_none()

    if not usuario or not usuario.activo:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario no encontrado o inactivo.",
        )

    new_payload = {
        "sub":   str(usuario.id),
        "email": usuario.email,
        "role":  usuario.rol.value,
    }

    return TokenResponse(
        access_token=create_access_token(new_payload),
        refresh_token=create_refresh_token(new_payload),
        rol=usuario.rol.value,
        nombre=usuario.nombre,
        user_id=str(usuario.id),
    )


@router.get("/me")
async def get_me(
    db: AsyncSession = Depends(get_db),
    payload: dict = Depends(get_current_user),
):
    """
    Retorna los datos del usuario autenticado actualmente.
    Útil para que el frontend valide la sesión al recargar.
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
        "id":          str(usuario.id),
        "nombre":      usuario.nombre,
        "email":       usuario.email,
        "rol":         usuario.rol.value,
        "activo":      usuario.activo,
        "ultimo_login": usuario.ultimo_login,
        "creado_en":   usuario.creado_en,
    }


@router.post("/change-password", status_code=status.HTTP_200_OK)
async def change_password(
    data: ChangePasswordRequest,
    db: AsyncSession = Depends(get_db),
    payload: dict = Depends(get_current_user),
):
    """
    Permite al usuario autenticado cambiar su contraseña.

    RNF-S01: Verifica la contraseña actual antes de permitir el cambio
    y valida que la nueva cumpla la política de seguridad.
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

    # Verificar contraseña actual
    if not verify_password(data.password_actual, usuario.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="La contraseña actual es incorrecta.",
        )

    # Evitar reutilizar la misma contraseña
    if verify_password(data.password_nuevo, usuario.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="La nueva contraseña no puede ser igual a la actual.",
        )

    usuario.password_hash = hash_password(data.password_nuevo)

    return {"message": "Contraseña actualizada exitosamente."}


@router.post("/logout", status_code=status.HTTP_200_OK)
async def logout(
    request: Request,
    payload: dict = Depends(get_current_user),
):
    """
    RNF-S05: Cierre de sesión.

    El token JWT es stateless, por lo que el logout real se maneja
    en el frontend eliminando el token del almacenamiento local.
    En producción se puede implementar una blacklist de tokens en Redis.
    """
    request.state.user_id = payload.get("sub", "anonymous")

    return {"message": "Sesión cerrada exitosamente."}