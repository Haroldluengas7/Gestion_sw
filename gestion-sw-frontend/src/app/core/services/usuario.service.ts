import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';

import { environment } from '../../../environments/environment';
import { Usuario, UsuarioUpdate, CambiarRolRequest, RolUsuario } from '../models/usuario';

@Injectable({ providedIn: 'root' })
export class UsuarioService {

  private readonly API = `${environment.apiUrl}/usuarios`;

  constructor(private http: HttpClient) {}

  listar(activo?: boolean): Observable<Usuario[]> {
    const params: any = {};
    if (activo !== undefined) params['activo'] = activo;
    return this.http.get<Usuario[]>(this.API, { params });
  }

  obtener(id: string): Observable<Usuario> {
    return this.http.get<Usuario>(`${this.API}/${id}`);
  }

  miPerfil(): Observable<Usuario> {
    return this.http.get<Usuario>(`${this.API}/me`);
  }

  actualizar(id: string, data: UsuarioUpdate): Observable<any> {
    return this.http.patch(`${this.API}/${id}`, data);
  }

  cambiarRol(id: string, rol: RolUsuario): Observable<any> {
    return this.http.patch(`${this.API}/${id}/rol`, { rol });
  }

  desactivar(id: string): Observable<any> {
    return this.http.patch(`${this.API}/${id}/desactivar`, {});
  }

  activar(id: string): Observable<any> {
    return this.http.patch(`${this.API}/${id}/activar`, {});
  }

  desbloquear(id: string): Observable<any> {
    return this.http.patch(`${this.API}/${id}/desbloquear`, {});
  }
}
