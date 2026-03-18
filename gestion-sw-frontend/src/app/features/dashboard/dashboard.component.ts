import { Component, OnInit } from '@angular/core';
import { AuthService } from '../../core/services/auth.service';
import { RiesgoService } from '../../core/services/riesgo.service';
import { SprintService } from '../../core/services/sprint.service';
import { IncidenteService } from '../../core/services/incidente.service';
import { forkJoin } from 'rxjs';

@Component({
  selector: 'app-dashboard',
  standalone: false,
  templateUrl: './dashboard.component.html',
  styleUrls: ['./dashboard.component.scss'],
})
export class DashboardComponent implements OnInit {

  nombreUsuario = '';
  rolUsuario    = '';
  loading       = true;

  // KPIs
  totalRiesgos      = 0;
  riesgosMuyAltos   = 0;
  riesgosAltos      = 0;
  totalIncidentes   = 0;
  incidentesAbiertos = 0;
  porcentajeSprint  = 0;
  horasEstimadas    = 0;
  horasReales       = 0;

  // Permisos para mostrar/ocultar secciones
  puedeVerRiesgos   = false;
  puedeVerSprint    = false;
  puedeVerAuditoria = false;

  constructor(
    private authService: AuthService,
    private riesgoService: RiesgoService,
    private sprintService: SprintService,
    private incidenteService: IncidenteService,
  ) {}

  ngOnInit(): void {
    this.nombreUsuario  = this.authService.getCurrentUserName() || 'Usuario';
    this.rolUsuario     = this.authService.getCurrentUserRole() || '';
    this.puedeVerRiesgos   = this.authService.hasPermission('read:riesgos');
    this.puedeVerSprint    = this.authService.hasPermission('read:sprint');
    this.puedeVerAuditoria = this.authService.hasPermission('read:auditoria');

    this.cargarKPIs();
  }

  private cargarKPIs(): void {
    const calls: any[] = [];

    if (this.puedeVerRiesgos) {
      calls.push(this.riesgoService.obtenerMatriz());
    }
    if (this.puedeVerSprint) {
      calls.push(this.sprintService.listarSprints(true));
    }

    calls.push(this.incidenteService.obtenerResumen());

    forkJoin(calls).subscribe({
      next: (results: any[]) => {
        let idx = 0;

        if (this.puedeVerRiesgos) {
          const matriz = results[idx++];
          this.totalRiesgos    = matriz.total;
          this.riesgosMuyAltos = matriz.por_nivel.muy_alto;
          this.riesgosAltos    = matriz.por_nivel.alto;
        }

        if (this.puedeVerSprint) {
          const sprints = results[idx++];
          if (sprints.length > 0) {
            this.cargarKanban(sprints[0].id);
          }
        }

        const resumenInc          = results[idx];
        this.totalIncidentes      = resumenInc.total;
        this.incidentesAbiertos   = resumenInc.por_estado?.abierto || 0;

        this.loading = false;
      },
      error: () => { this.loading = false; },
    });
  }

  private cargarKanban(sprintId: string): void {
    this.sprintService.obtenerKanban(sprintId).subscribe({
      next: (kanban) => {
        this.porcentajeSprint = kanban.resumen.porcentaje_avance;
        this.horasEstimadas   = kanban.resumen.horas_estimadas;
        this.horasReales      = kanban.resumen.horas_reales;
      },
    });
  }

  logout(): void {
    this.authService.logout();
  }
}
