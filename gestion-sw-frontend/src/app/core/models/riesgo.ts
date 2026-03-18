export type NivelRiesgo  = 'muy_alto' | 'alto' | 'medio' | 'bajo';
export type EstadoRiesgo = 'identificado' | 'en_tratamiento' | 'mitigado' | 'aceptado';

export interface Riesgo {
  id: string;
  codigo: string;
  nombre: string;
  descripcion?: string;
  activo_afectado?: string;
  amenaza: string;
  vulnerabilidad: string;
  probabilidad: number;
  impacto: number;
  score: number;
  nivel_riesgo: NivelRiesgo;
  estado: EstadoRiesgo;
  control_aplicado?: string;
  responsable_id?: string;
  creado_en: string;
  actualizado_en?: string;
}

export interface RiesgoCreate {
  codigo: string;
  nombre: string;
  descripcion?: string;
  activo_afectado?: string;
  amenaza: string;
  vulnerabilidad: string;
  probabilidad: number;
  impacto: number;
  control_aplicado?: string;
  responsable_id?: string;
}

export interface RiesgoUpdate {
  nombre?: string;
  descripcion?: string;
  amenaza?: string;
  vulnerabilidad?: string;
  probabilidad?: number;
  impacto?: number;
  estado?: EstadoRiesgo;
  control_aplicado?: string;
}

export interface MatrizResumen {
  total: number;
  por_nivel: Record<NivelRiesgo, number>;
  por_estado: Record<EstadoRiesgo, number>;
}

export const NIVEL_LABELS: Record<NivelRiesgo, string> = {
  muy_alto: 'Muy Alto',
  alto:     'Alto',
  medio:    'Medio',
  bajo:     'Bajo',
};

export const NIVEL_COLORS: Record<NivelRiesgo, string> = {
  muy_alto: '#E53935',
  alto:     '#FB8C00',
  medio:    '#FDD835',
  bajo:     '#43A047',
};

export const ESTADO_LABELS: Record<EstadoRiesgo, string> = {
  identificado:   'Identificado',
  en_tratamiento: 'En tratamiento',
  mitigado:       'Mitigado',
  aceptado:       'Aceptado',
};
