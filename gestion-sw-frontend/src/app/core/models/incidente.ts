export type EstadoIncidente  = 'abierto' | 'en_proceso' | 'resuelto' | 'cerrado';
export type CategoriaIncidente = 'Seguridad' | 'Hardware' | 'Software' | 'Red' | 'Acceso' | 'Otro';

export interface Incidente {
  id: string;
  codigo: string;
  titulo: string;
  descripcion?: string;
  categoria?: CategoriaIncidente;
  prioridad: string;
  estado: EstadoIncidente;
  reportado_por: string;
  asignado_a?: string;
  resolucion?: string;
  creado_en: string;
  resuelto_en?: string;
  tiempo_resolucion_horas?: number;
}

export interface IncidenteCreate {
  codigo: string;
  titulo: string;
  descripcion?: string;
  categoria?: CategoriaIncidente;
  prioridad: string;
}

export interface IncidenteUpdate {
  titulo?: string;
  descripcion?: string;
  categoria?: CategoriaIncidente;
  prioridad?: string;
  estado?: EstadoIncidente;
  asignado_a?: string;
  resolucion?: string;
}

export interface ResumenIncidentes {
  total: number;
  por_estado: Record<EstadoIncidente, number>;
  por_prioridad: Record<string, number>;
  por_categoria: Record<string, number>;
  tiempo_promedio_resolucion_horas?: number;
}

export const ESTADO_INCIDENTE_LABELS: Record<EstadoIncidente, string> = {
  abierto:    'Abierto',
  en_proceso: 'En proceso',
  resuelto:   'Resuelto',
  cerrado:    'Cerrado',
};

export const CATEGORIAS: CategoriaIncidente[] = [
  'Seguridad', 'Hardware', 'Software', 'Red', 'Acceso', 'Otro'
];
