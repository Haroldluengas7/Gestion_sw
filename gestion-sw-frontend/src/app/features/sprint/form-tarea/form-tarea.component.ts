import { Component, OnInit } from '@angular/core';
import { FormBuilder, FormGroup, Validators } from '@angular/forms';
import { ActivatedRoute, Router } from '@angular/router';
import { SprintService } from '../../../core/services/sprint.service';
import {
  Sprint,
  HistoriaUsuario,
  EstadoTarea,
  PrioridadTarea,
  ESTADO_LABELS,
  PRIORIDAD_LABELS,
} from '../../../core/models/sprint';

@Component({
  selector: 'app-form-tarea',
  standalone: false,
  templateUrl: './form-tarea.component.html',
  styleUrls: ['./form-tarea.component.scss'],
})
export class FormTareaComponent implements OnInit {

  form!:     FormGroup;
  loading   = false;
  guardando = false;
  errorMsg  = '';
  esEdicion = false;
  tareaId   = '';

  sprints:   Sprint[]          = [];
  historias: HistoriaUsuario[] = [];

  ESTADO_LABELS    = ESTADO_LABELS;
  PRIORIDAD_LABELS = PRIORIDAD_LABELS;

  prioridades: PrioridadTarea[] = ['alta', 'media', 'baja'];
  estados:     EstadoTarea[]    = ['pendiente', 'en_progreso', 'completada', 'bloqueada'];

  constructor(
    private fb: FormBuilder,
    private sprintService: SprintService,
    private router: Router,
    private route: ActivatedRoute,
  ) {}

  ngOnInit(): void {
    this.buildForm();
    this.cargarSprints();

    this.tareaId   = this.route.snapshot.paramMap.get('id') || '';
    this.esEdicion = !!this.tareaId && this.tareaId !== 'nueva';

    if (this.esEdicion) {
      this.cargarTarea();
    }

    // Cargar historias cuando cambia el sprint seleccionado
    this.form.get('sprint_id')?.valueChanges.subscribe((id) => {
      if (id) this.cargarHistorias(id);
    });
  }

  private buildForm(): void {
    this.form = this.fb.group({
      sprint_id:       ['', Validators.required],
      historia_id:     [null],
      titulo:          ['', [Validators.required, Validators.maxLength(200)]],
      descripcion:     [''],
      prioridad:       ['media', Validators.required],
      horas_estimadas: [0, [Validators.min(0)]],
      horas_reales:    [0, [Validators.min(0)]],
      estado:          ['pendiente'],
    });
  }

  private cargarSprints(): void {
    this.sprintService.listarSprints().subscribe({
      next: (data) => { this.sprints = data; },
      error: () => {},
    });
  }

  private cargarHistorias(sprintId: string): void {
    this.sprintService.listarHistorias(sprintId).subscribe({
      next: (data) => { this.historias = data; },
      error: () => {},
    });
  }

  private cargarTarea(): void {
    this.loading = true;
    this.sprintService.obtenerTarea(this.tareaId).subscribe({
      next: (t) => {
        this.form.patchValue({
          sprint_id:       t.sprint_id,
          historia_id:     t.historia_id,
          titulo:          t.titulo,
          descripcion:     t.descripcion,
          prioridad:       t.prioridad,
          horas_estimadas: t.horas_estimadas,
          horas_reales:    t.horas_reales,
          estado:          t.estado,
        });
        this.loading = false;
      },
      error: (err) => {
        this.errorMsg = err.mensaje || 'Error al cargar tarea.';
        this.loading  = false;
      },
    });
  }

  get f() { return this.form.controls; }

  onSubmit(): void {
    if (this.form.invalid) {
      this.form.markAllAsTouched();
      return;
    }

    this.guardando = true;
    this.errorMsg  = '';

    const data = this.form.getRawValue();

    const obs = this.esEdicion
      ? this.sprintService.actualizarTarea(this.tareaId, data)
      : this.sprintService.crearTarea(data);

    obs.subscribe({
      next: () => {
        this.guardando = false;
        this.router.navigate(['/sprint']);
      },
      error: (err) => {
        this.guardando = false;
        this.errorMsg  = err.mensaje || 'Error al guardar tarea.';
      },
    });
  }

  cancelar(): void {
    this.router.navigate(['/sprint']);
  }
}
