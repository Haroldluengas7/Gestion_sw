import { NgModule } from '@angular/core';
import { RouterModule, Routes } from '@angular/router';
import { AuthGuard } from './core/guards/auth.guard';
import { RoleGuard } from './core/guards/role.guard';

const routes: Routes = [

  // ── Redirección raíz ──────────────────────────────────────────────────────
  {
    path: '',
    redirectTo: 'dashboard',
    pathMatch: 'full',
  },

  // ── Auth (público) ────────────────────────────────────────────────────────
  {
    path: 'auth',
    loadChildren: () =>
      import('./features/auth/auth.module').then((m) => m.AuthModule),
  },

  // ── Dashboard (privado) ───────────────────────────────────────────────────
  {
    path: 'dashboard',
    canActivate: [AuthGuard],
    loadChildren: () =>
      import('./features/dashboard/dashboard.module').then((m) => m.DashboardModule),
  },

  // ── Gestión de Riesgos (privado, requiere permiso) ────────────────────────
  {
    path: 'riesgos',
    canActivate: [AuthGuard, RoleGuard],
    data: { permission: 'read:riesgos' },
    loadChildren: () =>
      import('./features/riesgos/riesgos.module').then((m) => m.RiesgosModule),
  },

  // ── Sprint Backlog (privado, requiere permiso) ────────────────────────────
  {
    path: 'sprint',
    canActivate: [AuthGuard, RoleGuard],
    data: { permission: 'read:sprint' },
    loadChildren: () =>
      import('./features/sprint/sprint.module').then((m) => m.SprintModule),
  },

  // ── Auditoría (privado, solo admin y auditor) ─────────────────────────────
  {
    path: 'auditoria',
    canActivate: [AuthGuard, RoleGuard],
    data: { permission: 'read:auditoria' },
    loadChildren: () =>
      import('./features/auditoria/auditoria.module').then((m) => m.AuditoriaModule),
  },

  // ── Incidentes ITIL (privado) ─────────────────────────────────────────────
  {
    path: 'incidentes',
    canActivate: [AuthGuard, RoleGuard],
    data: { permission: 'read:all' },
    loadChildren: () =>
      import('./features/incidentes/incidentes.module').then((m) => m.IncidentesModule),
  },

  // ── 404 ───────────────────────────────────────────────────────────────────
  {
    path: '**',
    redirectTo: 'dashboard',
  },
];

@NgModule({
  imports: [RouterModule.forRoot(routes)],
  exports: [RouterModule],
})
export class AppRoutingModule {}
