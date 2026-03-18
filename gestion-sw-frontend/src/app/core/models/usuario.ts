export type RolUsuario = 'admin' | 'supervisor' | 'developer' | 'auditor' | 'viewer';

export interface Usuario {
  id: string;
  nombre: string;
  email: string;
  rol: RolUsuario;
  activo: boolean;
  intentos_fallidos?: number;
  bloqueado_hasta?: string | null;
  ultimo_login?: string | null;
  creado_en: string;
}

export interface UsuarioUpdate {
  nombre?: string;
  email?: string;
}

export interface CambiarRolRequest {
  rol: RolUsuario;
}

export const ROL_LABELS: Record<RolUsuario, string> = {
  admin:      'Administrador',
  supervisor: 'Supervisor',
  developer:  'Desarrollador',
  auditor:    'Auditor',
  viewer:     'Visualizador',
};

export const ROL_PERMISOS: Record<RolUsuario, string[]> = {
  admin:      ['*'],
  supervisor: ['read:all', 'write:riesgos', 'write:sprint', 'read:auditoria'],
  developer:  ['read:sprint', 'write:sprint', 'read:riesgos'],
  auditor:    ['read:all', 'read:auditoria'],
  viewer:     ['read:sprint', 'read:riesgos'],
};
