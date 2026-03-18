import { Injectable } from '@angular/core';
import { CanActivate, ActivatedRouteSnapshot, Router } from '@angular/router';
import { AuthService } from '../services/auth.service';

@Injectable({ providedIn: 'root' })
export class RoleGuard implements CanActivate {

  constructor(private authService: AuthService, private router: Router) {}

  canActivate(route: ActivatedRouteSnapshot): boolean {
    // El permiso requerido se define en el data de la ruta:
    // { path: '...', canActivate: [RoleGuard], data: { permission: 'read:auditoria' } }
    const permission = route.data['permission'] as string;

    if (!permission) return true;

    if (this.authService.hasPermission(permission)) {
      return true;
    }

    // Sin permiso — redirigir al dashboard
    this.router.navigate(['/dashboard'], {
      queryParams: { error: 'sin_permiso' },
    });

    return false;
  }
}
