import { Injectable } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { Observable } from 'rxjs';

import { environment } from '../../../environments/environment';
import {
  Sprint,
  SprintCreate,
  HistoriaUsuario,
  HistoriaUsuarioCreate,
  Tarea,
  TareaCreate,
  TareaUpdate,
  KanbanResponse,
  EstadoTarea,
} from '../models/sprint';

@Injectable({ providedIn: 'root' })
export class SprintService {

  private readonly API = `${environment.apiUrl}/sprint`;

  constructor(private http: HttpClient) {}

  // ── Sprints ───────────────────────────────────────────────────────────────

  listarSprints(activo?: boolean): Observable<Sprint[]> {
    let params = new HttpParams();
    if (activo !== undefined) params = params.set('activo', activo);
    return this.http.get<Sprint[]>(`${this.API}/sprints`, { params });
  }

  obtenerSprint(id: string): Observable<Sprint> {
    return this.http.get<Sprint>(`${this.API}/sprints/${id}`);
  }

  crearSprint(data: SprintCreate): Observable<any> {
    return this.http.post(`${this.API}/sprints`, data);
  }

  actualizarSprint(id: string, data: Partial<SprintCreate>): Observable<any> {
    return this.http.patch(`${this.API}/sprints/${id}`, data);
  }

  // ── Historias de Usuario ──────────────────────────────────────────────────

  listarHistorias(sprintId?: string): Observable<HistoriaUsuario[]> {
    let params = new HttpParams();
    if (sprintId) params = params.set('sprint_id', sprintId);
    return this.http.get<HistoriaUsuario[]>(`${this.API}/historias`, { params });
  }

  obtenerHistoria(id: string): Observable<HistoriaUsuario> {
    return this.http.get<HistoriaUsuario>(`${this.API}/historias/${id}`);
  }

  crearHistoria(data: HistoriaUsuarioCreate): Observable<any> {
    return this.http.post(`${this.API}/historias`, data);
  }

  actualizarHistoria(id: string, data: Partial<HistoriaUsuarioCreate>): Observable<any> {
    return this.http.patch(`${this.API}/historias/${id}`, data);
  }

  eliminarHistoria(id: string): Observable<any> {
    return this.http.delete(`${this.API}/historias/${id}`);
  }

  // ── Tareas ────────────────────────────────────────────────────────────────

  listarTareas(sprintId?: string, estado?: EstadoTarea, usuarioId?: string): Observable<Tarea[]> {
    let params = new HttpParams();
    if (sprintId)  params = params.set('sprint_id', sprintId);
    if (estado)    params = params.set('estado', estado);
    if (usuarioId) params = params.set('usuario_id', usuarioId);
    return this.http.get<Tarea[]>(`${this.API}/tareas`, { params });
  }

  obtenerTarea(id: string): Observable<Tarea> {
    return this.http.get<Tarea>(`${this.API}/tareas/${id}`);
  }

  crearTarea(data: TareaCreate): Observable<any> {
    return this.http.post(`${this.API}/tareas`, data);
  }

  actualizarTarea(id: string, data: TareaUpdate): Observable<any> {
    return this.http.patch(`${this.API}/tareas/${id}`, data);
  }

  eliminarTarea(id: string): Observable<any> {
    return this.http.delete(`${this.API}/tareas/${id}`);
  }

  // ── Kanban ────────────────────────────────────────────────────────────────

  obtenerKanban(sprintId: string): Observable<KanbanResponse> {
    return this.http.get<KanbanResponse>(`${this.API}/kanban/${sprintId}`);
  }
}
