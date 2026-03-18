import { Injectable } from '@angular/core';
import {
  HttpRequest,
  HttpHandler,
  HttpEvent,
  HttpInterceptor,
  HttpErrorResponse,
} from '@angular/common/http';
import { Observable, throwError, catchError } from 'rxjs';
import { Router } from '@angular/router';

@Injectable()
export class ErrorInterceptor implements HttpInterceptor {

  constructor(private router: Router) {}

  intercept(request: HttpRequest<any>, next: HttpHandler): Observable<HttpEvent<any>> {
    return next.handle(request).pipe(
      catchError((error: HttpErrorResponse) => {
        const mensaje = this.getMensaje(error);
        console.error(`[HTTP ${error.status}] ${request.url} — ${mensaje}`);

        switch (error.status) {
          case 403:
            // Sin permisos — redirigir al dashboard con mensaje
            this.router.navigate(['/dashboard'], {
              queryParams: { error: 'sin_permiso' },
            });
            break;

          case 404:
            // Recurso no encontrado — dejar que el componente lo maneje
            break;

          case 429:
            // Rate limit — el componente muestra el mensaje de bloqueo
            break;

          case 500:
          case 502:
          case 503:
            // Error de servidor — redirigir a página de error
            console.error('[HTTP] Error del servidor:', mensaje);
            break;
        }

        return throwError(() => ({
          status:  error.status,
          mensaje: mensaje,
          raw:     error,
        }));
      })
    );
  }

  private getMensaje(error: HttpErrorResponse): string {
    if (error.error?.detail) {
      return error.error.detail;
    }
    if (typeof error.error === 'string') {
      return error.error;
    }
    switch (error.status) {
      case 400: return 'Datos inválidos en la solicitud.';
      case 401: return 'Sesión expirada. Por favor inicia sesión nuevamente.';
      case 403: return 'No tienes permisos para realizar esta acción.';
      case 404: return 'El recurso solicitado no fue encontrado.';
      case 429: return 'Demasiados intentos. Intenta más tarde.';
      case 500: return 'Error interno del servidor. Contacta al administrador.';
      default:  return 'Ocurrió un error inesperado.';
    }
  }
}
