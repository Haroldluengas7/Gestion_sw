export type EstadoTarea   = 'pendiente' | 'en_progreso' | 'completada' | 'bloqueada';
export type PrioridadTarea = 'alta' | 'media' | 'baja';

export interface Sprint {
  id: string;
  numero: number;
  nombre: string;
  objetivo?: string;
  fecha_inicio: string;
  fecha_fin: string;
  activo: boolean;
  creado_en: string;
}

export interface SprintCreate {
  numero: number;
  nombre: string;
  objetivo?: string;
  fecha_inicio: string;
  fecha_fin: string;
}

export interface HistoriaUsuario {
  id: string;
  sprint_id: string;
  codigo: string;
  titulo: string;
  descripcion?: string;
  criterios_aceptacion?: string;
  puntos: number;
  prioridad: PrioridadTarea;
  creado_en: string;
}

export interface HistoriaUsuarioCreate {
  sprint_id: string;
  codigo: string;
  titulo: string;
  descripcion?: string;
  criterios_aceptacion?: string;
  puntos: number;
  prioridad: PrioridadTarea;
}

export interface Tarea {
  id: string;
  sprint_id: string;
  historia_id?: string;
  usuario_id?: string;
  titulo: string;
  descripcion?: string;
  estado: EstadoTarea;
  prioridad: PrioridadTarea;
  horas_estimadas: number;
  horas_reales: number;
  creado_en: string;
  actualizado_en?: string;
}

export interface TareaCreate {
  sprint_id: string;
  historia_id?: string;
  titulo: string;
  descripcion?: string;
  prioridad: PrioridadTarea;
  horas_estimadas: number;
}

export interface TareaUpdate {
  titulo?: string;
  descripcion?: string;
  estado?: EstadoTarea;
  prioridad?: PrioridadTarea;
  usuario_id?: string;
  horas_estimadas?: number;
  horas_reales?: number;
}

export interface KanbanColumnas {
  pendiente:   Tarea[];
  en_progreso: Tarea[];
  completada:  Tarea[];
  bloqueada:   Tarea[];
}

export interface KanbanResumen {
  total: number;
  pendiente: number;
  en_progreso: number;
  completadas: number;
  bloqueadas: number;
  porcentaje_avance: number;
  horas_estimadas: number;
  horas_reales: number;
}

export interface KanbanResponse {
  sprint:   Sprint;
  columnas: KanbanColumnas;
  resumen:  KanbanResumen;
}

export const ESTADO_LABELS: Record<EstadoTarea, string> = {
  pendiente:   'Pendiente',
  en_progreso: 'En progreso',
  completada:  'Completada',
  bloqueada:   'Bloqueada',
};

export const PRIORIDAD_LABELS: Record<PrioridadTarea, string> = {
  alta:  'Alta',
  media: 'Media',
  baja:  'Baja',
};
