import enum
import uuid

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    Enum as SAEnum,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.core.database import Base


# ══════════════════════════════════════════════════════════════════════════════
# ENUMS
# ══════════════════════════════════════════════════════════════════════════════

class RolUsuario(str, enum.Enum):
    admin      = "admin"
    supervisor = "supervisor"
    developer  = "developer"
    auditor    = "auditor"
    viewer     = "viewer"


class NivelRiesgo(str, enum.Enum):
    muy_alto = "muy_alto"
    alto     = "alto"
    medio    = "medio"
    bajo     = "bajo"


class EstadoRiesgo(str, enum.Enum):
    identificado    = "identificado"
    en_tratamiento  = "en_tratamiento"
    mitigado        = "mitigado"
    aceptado        = "aceptado"


class EstadoTarea(str, enum.Enum):
    pendiente   = "pendiente"
    en_progreso = "en_progreso"
    completada  = "completada"
    bloqueada   = "bloqueada"


class PrioridadTarea(str, enum.Enum):
    alta  = "alta"
    media = "media"
    baja  = "baja"


class EstadoIncidente(str, enum.Enum):
    abierto    = "abierto"
    en_proceso = "en_proceso"
    resuelto   = "resuelto"
    cerrado    = "cerrado"


# ══════════════════════════════════════════════════════════════════════════════
# MODELO: Usuario
# ISO 27001 RNF-S01 · RNF-S02 · RNF-S07
# ══════════════════════════════════════════════════════════════════════════════

class Usuario(Base):
    __tablename__ = "usuarios"

    id            = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    nombre        = Column(String(100), nullable=False)
    email         = Column(String(150), unique=True, nullable=False, index=True)

    # RNF-S01: contraseña almacenada como hash bcrypt, nunca en texto plano
    password_hash = Column(String(255), nullable=False)

    # RNF-S02: rol que determina los permisos del usuario (RBAC)
    rol           = Column(SAEnum(RolUsuario), nullable=False, default=RolUsuario.viewer)

    activo        = Column(Boolean, nullable=False, default=True)

    # RNF-S07: control de intentos fallidos para bloqueo por fuerza bruta
    intentos_fallidos = Column(Integer, nullable=False, default=0)
    bloqueado_hasta   = Column(DateTime(timezone=True), nullable=True)

    # RNF-S05: registro de último acceso para gestión de sesiones
    ultimo_login  = Column(DateTime(timezone=True), nullable=True)

    creado_en     = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    actualizado_en = Column(DateTime(timezone=True), onupdate=func.now(), nullable=True)

    # ── Relaciones ────────────────────────────────────────────────────────────
    tareas_asignadas = relationship(
        "Tarea",
        back_populates="asignado_a",
        foreign_keys="Tarea.usuario_id",
    )
    riesgos_responsable = relationship(
        "Riesgo",
        back_populates="responsable",
        foreign_keys="Riesgo.responsable_id",
    )
    audit_logs = relationship(
        "AuditLog",
        back_populates="usuario",
        foreign_keys="AuditLog.usuario_id",
    )
    incidentes_reportados = relationship(
        "Incidente",
        back_populates="reportado_por_usuario",
        foreign_keys="Incidente.reportado_por",
    )
    incidentes_asignados = relationship(
        "Incidente",
        back_populates="asignado_a_usuario",
        foreign_keys="Incidente.asignado_a",
    )

    def __repr__(self) -> str:
        return f"<Usuario id={self.id} email={self.email} rol={self.rol}>"


# ══════════════════════════════════════════════════════════════════════════════
# MODELO: Riesgo
# COBIT · ISO 27001
# ══════════════════════════════════════════════════════════════════════════════

class Riesgo(Base):
    __tablename__ = "riesgos"

    id               = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # Código único legible: RSG-001, RSG-002, etc.
    codigo           = Column(String(20), unique=True, nullable=False, index=True)

    nombre           = Column(String(200), nullable=False)
    descripcion      = Column(Text, nullable=True)

    # Activo afectado, amenaza y vulnerabilidad — metodología COBIT
    activo_afectado  = Column(String(200), nullable=True)
    amenaza          = Column(String(200), nullable=False)
    vulnerabilidad   = Column(String(200), nullable=False)

    # Probabilidad e impacto en escala 1-5 — resultado calcula nivel_riesgo
    probabilidad     = Column(Integer, nullable=False)
    impacto          = Column(Integer, nullable=False)
    nivel_riesgo     = Column(SAEnum(NivelRiesgo), nullable=True)

    estado           = Column(SAEnum(EstadoRiesgo), nullable=False, default=EstadoRiesgo.identificado)
    control_aplicado = Column(Text, nullable=True)

    responsable_id   = Column(UUID(as_uuid=True), ForeignKey("usuarios.id"), nullable=True)

    creado_en        = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    actualizado_en   = Column(DateTime(timezone=True), onupdate=func.now(), nullable=True)

    # ── Relaciones ────────────────────────────────────────────────────────────
    responsable = relationship(
        "Usuario",
        back_populates="riesgos_responsable",
        foreign_keys=[responsable_id],
    )

    def __repr__(self) -> str:
        return f"<Riesgo codigo={self.codigo} nivel={self.nivel_riesgo}>"


# ══════════════════════════════════════════════════════════════════════════════
# MODELO: Sprint
# Scrum
# ══════════════════════════════════════════════════════════════════════════════

class Sprint(Base):
    __tablename__ = "sprints"

    id           = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    numero       = Column(Integer, nullable=False)
    nombre       = Column(String(150), nullable=False)
    objetivo     = Column(Text, nullable=True)
    fecha_inicio = Column(DateTime(timezone=True), nullable=False)
    fecha_fin    = Column(DateTime(timezone=True), nullable=False)
    activo       = Column(Boolean, nullable=False, default=True)
    creado_en    = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # ── Relaciones ────────────────────────────────────────────────────────────
    tareas = relationship(
        "Tarea",
        back_populates="sprint",
        cascade="all, delete-orphan",
    )
    historias = relationship(
        "HistoriaUsuario",
        back_populates="sprint",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<Sprint numero={self.numero} nombre={self.nombre}>"


# ══════════════════════════════════════════════════════════════════════════════
# MODELO: Historia de Usuario
# Scrum
# ══════════════════════════════════════════════════════════════════════════════

class HistoriaUsuario(Base):
    __tablename__ = "historias_usuario"

    id                   = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    sprint_id            = Column(UUID(as_uuid=True), ForeignKey("sprints.id"), nullable=False)

    # Código legible: HU-001, HU-002, etc.
    codigo               = Column(String(20), nullable=False)

    titulo               = Column(String(200), nullable=False)

    # Formato: "Como [rol] quiero [acción] para [beneficio]"
    descripcion          = Column(Text, nullable=True)
    criterios_aceptacion = Column(Text, nullable=True)

    # Story points para estimación Scrum
    puntos               = Column(Integer, nullable=False, default=1)
    prioridad            = Column(SAEnum(PrioridadTarea), nullable=False, default=PrioridadTarea.media)

    creado_en            = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # ── Relaciones ────────────────────────────────────────────────────────────
    sprint = relationship(
        "Sprint",
        back_populates="historias",
    )
    tareas = relationship(
        "Tarea",
        back_populates="historia",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<HistoriaUsuario codigo={self.codigo} titulo={self.titulo}>"


# ══════════════════════════════════════════════════════════════════════════════
# MODELO: Tarea (Sprint Backlog)
# Scrum
# ══════════════════════════════════════════════════════════════════════════════

class Tarea(Base):
    __tablename__ = "tareas"

    id              = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    sprint_id       = Column(UUID(as_uuid=True), ForeignKey("sprints.id"), nullable=False)
    historia_id     = Column(UUID(as_uuid=True), ForeignKey("historias_usuario.id"), nullable=True)
    usuario_id      = Column(UUID(as_uuid=True), ForeignKey("usuarios.id"), nullable=True)

    titulo          = Column(String(200), nullable=False)
    descripcion     = Column(Text, nullable=True)

    estado          = Column(SAEnum(EstadoTarea), nullable=False, default=EstadoTarea.pendiente)
    prioridad       = Column(SAEnum(PrioridadTarea), nullable=False, default=PrioridadTarea.media)

    horas_estimadas = Column(Float, nullable=False, default=0.0)
    horas_reales    = Column(Float, nullable=False, default=0.0)

    creado_en       = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    actualizado_en  = Column(DateTime(timezone=True), onupdate=func.now(), nullable=True)

    # ── Relaciones ────────────────────────────────────────────────────────────
    sprint = relationship(
        "Sprint",
        back_populates="tareas",
    )
    historia = relationship(
        "HistoriaUsuario",
        back_populates="tareas",
    )
    asignado_a = relationship(
        "Usuario",
        back_populates="tareas_asignadas",
        foreign_keys=[usuario_id],
    )

    def __repr__(self) -> str:
        return f"<Tarea titulo={self.titulo} estado={self.estado}>"


# ══════════════════════════════════════════════════════════════════════════════
# MODELO: AuditLog
# ISO 27001 RNF-S04
# ══════════════════════════════════════════════════════════════════════════════

class AuditLog(Base):
    __tablename__ = "audit_logs"

    id            = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # Puede ser null si el request es anónimo (login fallido, por ejemplo)
    usuario_id    = Column(UUID(as_uuid=True), ForeignKey("usuarios.id"), nullable=True)

    # Tipo de acción: CREATE, READ, UPDATE, DELETE, LOGIN, LOGOUT, LOGIN_FAILED
    accion        = Column(String(100), nullable=False)

    # Tabla o recurso afectado: "usuarios", "riesgos", "tareas", etc.
    entidad       = Column(String(100), nullable=True)

    # ID del registro afectado
    entidad_id    = Column(String(100), nullable=True)

    # Estado anterior y nuevo en formato JSON (para trazabilidad completa)
    datos_previos = Column(Text, nullable=True)
    datos_nuevos  = Column(Text, nullable=True)

    # Datos de red
    ip_address    = Column(String(45), nullable=True)   # soporta IPv6
    endpoint      = Column(String(200), nullable=True)
    status_code   = Column(Integer, nullable=True)
    duration_ms   = Column(Float, nullable=True)

    creado_en     = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    # ── Relaciones ────────────────────────────────────────────────────────────
    usuario = relationship(
        "Usuario",
        back_populates="audit_logs",
        foreign_keys=[usuario_id],
    )

    def __repr__(self) -> str:
        return f"<AuditLog accion={self.accion} entidad={self.entidad} ip={self.ip_address}>"


# ══════════════════════════════════════════════════════════════════════════════
# MODELO: Incidente
# ITIL
# ══════════════════════════════════════════════════════════════════════════════

class Incidente(Base):
    __tablename__ = "incidentes"

    id            = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    # Código único legible: INC-001, INC-002, etc.
    codigo        = Column(String(20), unique=True, nullable=False, index=True)

    titulo        = Column(String(200), nullable=False)
    descripcion   = Column(Text, nullable=True)

    # Categoría ITIL: Seguridad, Hardware, Software, Red, Acceso
    categoria     = Column(String(100), nullable=True)

    prioridad     = Column(SAEnum(PrioridadTarea), nullable=False, default=PrioridadTarea.media)
    estado        = Column(SAEnum(EstadoIncidente), nullable=False, default=EstadoIncidente.abierto)

    reportado_por = Column(UUID(as_uuid=True), ForeignKey("usuarios.id"), nullable=False)
    asignado_a    = Column(UUID(as_uuid=True), ForeignKey("usuarios.id"), nullable=True)

    resolucion    = Column(Text, nullable=True)

    creado_en     = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    resuelto_en   = Column(DateTime(timezone=True), nullable=True)

    # ── Relaciones ────────────────────────────────────────────────────────────
    reportado_por_usuario = relationship(
        "Usuario",
        back_populates="incidentes_reportados",
        foreign_keys=[reportado_por],
    )
    asignado_a_usuario = relationship(
        "Usuario",
        back_populates="incidentes_asignados",
        foreign_keys=[asignado_a],
    )

    def __repr__(self) -> str:
        return f"<Incidente codigo={self.codigo} estado={self.estado}>"