import { Injectable } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { Observable } from 'rxjs';

import { environment } from '../../../environments/environment';

export interface AuditLog {
  id: string;
  usuario_id: string | null;
  accion: string;
  entidad: string | null;
  entidad_id: string | null;
  ip_address: string | null;
  endpoint: string | null;
  status_code: number | null;
  duration_ms: number | null;
  creado_en: string;
  // solo en detalle
  datos_previos?: string;
  datos_nuevos?: string;
}

export interface ResumenAuditoria {
  total_registros: number;
  por_accion: Record<string, number>;
  por_entidad: Record<string, number>;
  errores_500: number;
  advertencias_400: number;
}

export interface FiltrosLog {
  usuario_id?: string;
  accion?: string;
  entidad?: string;
  fecha_desde?: string;
  fecha_hasta?: string;
  ip_address?: string;
  limit?: number;
  offset?: number;
}

@Injectable({ providedIn: 'root' })
export class AuditoriaService {

  private readonly API = `${environment.apiUrl}/auditoria`;

  constructor(private http: HttpClient) {}

  listarLogs(filtros: FiltrosLog = {}): Observable<AuditLog[]> {
    let params = new HttpParams();

    Object.entries(filtros).forEach(([key, value]) => {
      if (value !== undefined && value !== null && value !== '') {
        params = params.set(key, String(value));
      }
    });

    return this.http.get<AuditLog[]>(`${this.API}/logs`, { params });
  }

  obtenerLog(id: string): Observable<AuditLog> {
    return this.http.get<AuditLog>(`${this.API}/logs/${id}`);
  }

  obtenerResumen(): Observable<ResumenAuditoria> {
    return this.http.get<ResumenAuditoria>(`${this.API}/resumen`);
  }
}
