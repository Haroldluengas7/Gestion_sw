import { Injectable } from '@angular/core';
import { HttpClient, HttpHeaders } from '@angular/common/http';
import { Router } from '@angular/router';
import { BehaviorSubject, Observable, tap, catchError, throwError } from 'rxjs';
import { jwtDecode } from 'jwt-decode';

import { environment } from '../../../environments/environment';
import {
  LoginRequest,
  RegisterRequest,
  TokenPayload,
  TokenResponse,
  ChangePasswordRequest,
} from '../models/auth';

@Injectable({ providedIn: 'root' })
export class AuthService {

  private readonly API   = environment.apiUrl;
  private readonly TOKEN_KEY   = 'access_token';
  private readonly REFRESH_KEY = 'refresh_token';
  private readonly USER_KEY    = 'current_user';

  // Observable para que los componentes reaccionen al cambio de sesión
  private loggedIn$ = new BehaviorSubject<boolean>(this.hasValidToken());
  isLoggedIn$ = this.loggedIn$.asObservable();

  constructor(private http: HttpClient, private router: Router) {}

  // ── Login ────────────────────────────────────────────────────────────────
  login(data: LoginRequest): Observable<TokenResponse> {
    // OAuth2 requiere form-urlencoded, NO JSON
    const body = new URLSearchParams();
    body.set('username', data.username);
    body.set('password', data.password);

    const headers = new HttpHeaders({
      'Content-Type': 'application/x-www-form-urlencoded',
    });

    return this.http
      .post<TokenResponse>(`${this.API}/auth/login`, body.toString(), { headers })
      .pipe(
        tap((res) => this.saveSession(res)),
        catchError((err) => throwError(() => err))
      );
  }

  // ── Register ─────────────────────────────────────────────────────────────
  register(data: RegisterRequest): Observable<any> {
    return this.http.post(`${this.API}/auth/register`, data);
  }

  // ── Logout ───────────────────────────────────────────────────────────────
  logout(): void {
    // Notificar al backend (fire & forget)
    this.http.post(`${this.API}/auth/logout`, {}).subscribe();

    this.clearSession();
    this.loggedIn$.next(false);
    this.router.navigate(['/auth/login']);
  }

  // ── Refresh token ─────────────────────────────────────────────────────────
  refreshToken(): Observable<TokenResponse> {
    const refresh_token = this.getRefreshToken();

    if (!refresh_token) {
      this.logout();
      return throwError(() => new Error('No hay refresh token'));
    }

    return this.http
      .post<TokenResponse>(`${this.API}/auth/refresh`, { refresh_token })
      .pipe(
        tap((res) => this.saveSession(res)),
        catchError((err) => {
          this.logout();
          return throwError(() => err);
        })
      );
  }

  // ── Change password ──────────────────────────────────────────────────────
  changePassword(data: ChangePasswordRequest): Observable<any> {
    return this.http.post(`${this.API}/auth/change-password`, data);
  }

  // ── Getters de sesión ─────────────────────────────────────────────────────
  getAccessToken(): string | null {
    return localStorage.getItem(this.TOKEN_KEY);
  }

  getRefreshToken(): string | null {
    return localStorage.getItem(this.REFRESH_KEY);
  }

  getTokenPayload(): TokenPayload | null {
    const token = this.getAccessToken();
    if (!token) return null;
    try {
      return jwtDecode<TokenPayload>(token);
    } catch {
      return null;
    }
  }

  getCurrentUserId(): string | null {
    return this.getTokenPayload()?.sub ?? null;
  }

  getCurrentUserRole(): string | null {
    return this.getTokenPayload()?.role ?? null;
  }

  getCurrentUserName(): string | null {
    const stored = localStorage.getItem(this.USER_KEY);
    return stored ? JSON.parse(stored).nombre : null;
  }

  isLoggedIn(): boolean {
    return this.hasValidToken();
  }

  hasPermission(permission: string): boolean {
    const role = this.getCurrentUserRole();
    if (!role) return false;

    const permisos: Record<string, string[]> = {
      admin:      ['*'],
      supervisor: ['read:all', 'write:riesgos', 'write:sprint', 'read:auditoria'],
      developer:  ['read:sprint', 'write:sprint', 'read:riesgos'],
      auditor:    ['read:all', 'read:auditoria'],
      viewer:     ['read:sprint', 'read:riesgos'],
    };

    const rolePerms = permisos[role] ?? [];
    return rolePerms.includes('*') || rolePerms.includes(permission);
  }

  // ── Helpers privados ─────────────────────────────────────────────────────
  private saveSession(res: TokenResponse): void {
    localStorage.setItem(this.TOKEN_KEY, res.access_token);
    localStorage.setItem(this.REFRESH_KEY, res.refresh_token);
    localStorage.setItem(
      this.USER_KEY,
      JSON.stringify({ nombre: res.nombre, rol: res.rol, id: res.user_id })
    );
    this.loggedIn$.next(true);
  }

  private clearSession(): void {
    localStorage.removeItem(this.TOKEN_KEY);
    localStorage.removeItem(this.REFRESH_KEY);
    localStorage.removeItem(this.USER_KEY);
  }

  private hasValidToken(): boolean {
    const token = this.getAccessToken();
    if (!token) return false;
    try {
      const payload = jwtDecode<TokenPayload>(token);
      // Verificar que no haya expirado (exp está en segundos)
      return payload.exp * 1000 > Date.now();
    } catch {
      return false;
    }
  }
}
