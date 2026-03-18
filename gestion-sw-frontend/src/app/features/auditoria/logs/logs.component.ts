import { Component, OnInit } from '@angular/core';
import { Router } from '@angular/router';
import {
  AuditoriaService,
  AuditLog,
  ResumenAuditoria,
  FiltrosLog,
} from '../../../core/services/auditoria.service';

@Component({
  selector: 'app-logs',
  standalone: false,
  templateUrl: './logs.component.html',
  styleUrls: ['./logs.component.scss'],
})
export class LogsComponent implements OnInit {

  logs:    AuditLog[]          = [];
  resumen: ResumenAuditoria | null = null;
  loading         = true;
  loadingResumen  = true;
  errorMsg        = '';

  // Log seleccionado para ver detalle
  logDetalle: AuditLog | null = null;

  // Filtros
  filtros: FiltrosLog = {
    limit:  50,
    offset: 0,
  };

  filtroAccion  = '';
  filtroEntidad = '';
  filtroIP      = '';
  filtroDesde   = '';
  filtroHasta   = '';

  accionesOpciones = [
    'LOGIN', 'LOGOUT', 'LOGIN_FAILED',
    'CREATE', 'READ', 'UPDATE', 'DELETE',
  ];

  entidadesOpciones = [
    'usuarios', 'riesgos', 'tareas',
    'sprints', 'incidentes', 'historias_usuario',
  ];

  constructor(
    private auditoriaService: AuditoriaService,
    private router: Router,
  ) {}

  ngOnInit(): void {
    this.cargarResumen();
    this.cargarLogs();
  }

  cargarResumen(): void {
    this.loadingResumen = true;
    this.auditoriaService.obtenerResumen().subscribe({
      next: (data) => {
        this.resumen        = data;
        this.loadingResumen = false;
      },
      error: () => { this.loadingResumen = false; },
    });
  }

  cargarLogs(): void {
    this.loading = true;

    const filtrosActivos: FiltrosLog = {
      limit:       this.filtros.limit,
      offset:      this.filtros.offset,
      accion:      this.filtroAccion   || undefined,
      entidad:     this.filtroEntidad  || undefined,
      ip_address:  this.filtroIP       || undefined,
      fecha_desde: this.filtroDesde    || undefined,
      fecha_hasta: this.filtroHasta    || undefined,
    };

    this.auditoriaService.listarLogs(filtrosActivos).subscribe({
      next: (data) => {
        this.logs    = data;
        this.loading = false;
      },
      error: (err) => {
        this.errorMsg = err.mensaje || 'Error al cargar logs.';
        this.loading  = false;
      },
    });
  }

  aplicarFiltros(): void {
    this.filtros.offset = 0;
    this.cargarLogs();
  }

  limpiarFiltros(): void {
    this.filtroAccion   = '';
    this.filtroEntidad  = '';
    this.filtroIP       = '';
    this.filtroDesde    = '';
    this.filtroHasta    = '';
    this.filtros.offset = 0;
    this.cargarLogs();
  }

  verDetalle(log: AuditLog): void {
    this.auditoriaService.obtenerLog(log.id).subscribe({
      next: (data) => { this.logDetalle = data; },
      error: () => { this.logDetalle = log; },
    });
  }

  cerrarDetalle(): void {
    this.logDetalle = null;
  }

  volver(): void {
    this.router.navigate(['/dashboard']);
  }

  getStatusClass(code: number | null): string {
    if (!code)       return 'status-unknown';
    if (code >= 500) return 'status-error';
    if (code >= 400) return 'status-warn';
    return 'status-ok';
  }

  getAccionClass(accion: string): string {
    const clases: Record<string, string> = {
      LOGIN:        'accion-login',
      LOGOUT:       'accion-logout',
      LOGIN_FAILED: 'accion-failed',
      CREATE:       'accion-create',
      UPDATE:       'accion-update',
      DELETE:       'accion-delete',
    };
    return clases[accion] || 'accion-default';
  }

  formatFecha(iso: string): string {
    const d = new Date(iso);
    return d.toLocaleString('es-CO', {
      day:    '2-digit',
      month:  '2-digit',
      year:   'numeric',
      hour:   '2-digit',
      minute: '2-digit',
      second: '2-digit',
    });
  }

  formatJson(raw: string | undefined): string {
    if (!raw) return '—';
    try {
      return JSON.stringify(JSON.parse(raw), null, 2);
    } catch {
      return raw;
    }
  }

  // Top acciones para el resumen
  get topAcciones(): { accion: string; count: number }[] {
    if (!this.resumen) return [];
    return Object.entries(this.resumen.por_accion)
      .map(([accion, count]) => ({ accion, count }))
      .sort((a, b) => b.count - a.count)
      .slice(0, 5);
  }
}
