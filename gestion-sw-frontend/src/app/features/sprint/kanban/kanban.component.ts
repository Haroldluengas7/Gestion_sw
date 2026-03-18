import { Component, OnInit } from '@angular/core';
import { Router } from '@angular/router';
import { SprintService } from '../../../core/services/sprint.service';
import { AuthService } from '../../../core/services/auth.service';
import {
  Sprint,
  KanbanResponse,
  Tarea,
  EstadoTarea,
  ESTADO_LABELS,
  PRIORIDAD_LABELS,
} from '../../../core/models/sprint';

@Component({
  selector: 'app-kanban',
  standalone: false,
  templateUrl: './kanban.component.html',
  styleUrls: ['./kanban.component.scss'],
})
export class KanbanComponent implements OnInit {

  sprints:       Sprint[]          = [];
  sprintActivo:  Sprint | null     = null;
  kanban:        KanbanResponse | null = null;
  loading        = true;
  errorMsg       = '';
  actualizandoId = '';

  ESTADO_LABELS   = ESTADO_LABELS;
  PRIORIDAD_LABELS = PRIORIDAD_LABELS;

  columnas: { key: EstadoTarea; label: string; color: string }[] = [
    { key: 'pendiente',   label: 'Pendiente',   color: '#6b7280' },
    { key: 'en_progreso', label: 'En progreso', color: '#2563eb' },
    { key: 'completada',  label: 'Completada',  color: '#16a34a' },
    { key: 'bloqueada',   label: 'Bloqueada',   color: '#dc2626' },
  ];

  puedeEditar = false;

  constructor(
    private sprintService: SprintService,
    private authService: AuthService,
    private router: Router,
  ) {}

  ngOnInit(): void {
    this.puedeEditar = this.authService.hasPermission('write:sprint');
    this.cargarSprints();
  }

  cargarSprints(): void {
    this.loading = true;
    this.sprintService.listarSprints(true).subscribe({
      next: (sprints) => {
        this.sprints = sprints;
        if (sprints.length > 0) {
          this.seleccionarSprint(sprints[0]);
        } else {
          this.loading = false;
        }
      },
      error: (err) => {
        this.errorMsg = err.mensaje || 'Error al cargar sprints.';
        this.loading  = false;
      },
    });
  }

  seleccionarSprint(sprint: Sprint): void {
    this.sprintActivo = sprint;
    this.loading      = true;

    this.sprintService.obtenerKanban(sprint.id).subscribe({
      next: (kanban) => {
        this.kanban  = kanban;
        this.loading = false;
      },
      error: (err) => {
        this.errorMsg = err.mensaje || 'Error al cargar kanban.';
        this.loading  = false;
      },
    });
  }

  getTareas(columna: EstadoTarea): Tarea[] {
    return this.kanban?.columnas[columna] ?? [];
  }

  cambiarEstado(tarea: Tarea, nuevoEstado: EstadoTarea): void {
    if (!this.puedeEditar || tarea.estado === nuevoEstado) return;

    this.actualizandoId = tarea.id;

    this.sprintService.actualizarTarea(tarea.id, { estado: nuevoEstado }).subscribe({
      next: () => {
        this.actualizandoId = '';
        if (this.sprintActivo) {
          this.seleccionarSprint(this.sprintActivo);
        }
      },
      error: (err) => {
        this.errorMsg       = err.mensaje || 'Error al actualizar tarea.';
        this.actualizandoId = '';
      },
    });
  }

  nuevaTarea(): void {
    this.router.navigate(['/sprint/tareas/nueva']);
  }

  editarTarea(id: string): void {
    this.router.navigate(['/sprint/tareas', id]);
  }

  irALista(): void {
    this.router.navigate(['/sprint/tareas']);
  }

  getPrioridadClass(prioridad: string): string {
    const clases: Record<string, string> = {
      alta:  'prioridad-alta',
      media: 'prioridad-media',
      baja:  'prioridad-baja',
    };
    return clases[prioridad] || '';
  }

  getEstadosSiguientes(actual: EstadoTarea): EstadoTarea[] {
    const flujo: Record<EstadoTarea, EstadoTarea[]> = {
      pendiente:   ['en_progreso', 'bloqueada'],
      en_progreso: ['completada',  'bloqueada', 'pendiente'],
      completada:  ['en_progreso'],
      bloqueada:   ['pendiente',   'en_progreso'],
    };
    return flujo[actual] ?? [];
  }
}
