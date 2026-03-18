import { Injectable } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { Observable } from 'rxjs';

import { environment } from '../../../environments/environment';
import {
  Incidente,
  IncidenteCreate,
  IncidenteUpdate,
  ResumenIncidentes,
  EstadoIncidente,
} from '../models/incidente';

@Injectable({ providedIn: 'root' })
export class IncidenteService {

  private readonly API = `${environment.apiUrl}/incidentes`;

  constructor(private http: HttpClient) {}

  listar(estado?: EstadoIncidente, prioridad?: string, categoria?: string): Observable<Incidente[]> {
    let params = new HttpParams();
    if (estado)    params = params.set('estado', estado);
    if (prioridad) params = params.set('prioridad', prioridad);
    if (categoria) params = params.set('categoria', categoria);
    return this.http.get<Incidente[]>(this.API, { params });
  }

  obtener(id: string): Observable<Incidente> {
    return this.http.get<Incidente>(`${this.API}/${id}`);
  }

  crear(data: IncidenteCreate): Observable<any> {
    return this.http.post(this.API, data);
  }

  actualizar(id: string, data: IncidenteUpdate): Observable<any> {
    return this.http.patch(`${this.API}/${id}`, data);
  }

  eliminar(id: string): Observable<any> {
    return this.http.delete(`${this.API}/${id}`);
  }

  obtenerResumen(): Observable<ResumenIncidentes> {
    return this.http.get<ResumenIncidentes>(`${this.API}/resumen`);
  }
}
