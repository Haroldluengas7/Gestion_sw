import { Injectable } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { Observable } from 'rxjs';

import { environment } from '../../../environments/environment';
import {
  Riesgo,
  RiesgoCreate,
  RiesgoUpdate,
  MatrizResumen,
  NivelRiesgo,
  EstadoRiesgo,
} from '../models/riesgo';

@Injectable({ providedIn: 'root' })
export class RiesgoService {

  private readonly API = `${environment.apiUrl}/riesgos`;

  constructor(private http: HttpClient) {}

  listar(nivel?: NivelRiesgo, estado?: EstadoRiesgo): Observable<Riesgo[]> {
    let params = new HttpParams();
    if (nivel)  params = params.set('nivel', nivel);
    if (estado) params = params.set('estado', estado);
    return this.http.get<Riesgo[]>(this.API, { params });
  }

  obtener(id: string): Observable<Riesgo> {
    return this.http.get<Riesgo>(`${this.API}/${id}`);
  }

  crear(data: RiesgoCreate): Observable<any> {
    return this.http.post(this.API, data);
  }

  actualizar(id: string, data: RiesgoUpdate): Observable<any> {
    return this.http.put(`${this.API}/${id}`, data);
  }

  eliminar(id: string): Observable<any> {
    return this.http.delete(`${this.API}/${id}`);
  }

  obtenerMatriz(): Observable<MatrizResumen> {
    return this.http.get<MatrizResumen>(`${this.API}/matriz`);
  }

  // Calcular nivel localmente para previsualización en formulario
  calcularNivel(probabilidad: number, impacto: number): NivelRiesgo {
    const score = probabilidad * impacto;
    if (score >= 20) return 'muy_alto';
    if (score >= 12) return 'alto';
    if (score >= 6)  return 'medio';
    return 'bajo';
  }
}
