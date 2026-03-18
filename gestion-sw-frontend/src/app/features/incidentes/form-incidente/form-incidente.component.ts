import { Component, OnInit } from '@angular/core';
import { FormBuilder, FormGroup, Validators } from '@angular/forms';
import { ActivatedRoute, Router } from '@angular/router';
import { IncidenteService } from '../../../core/services/incidente.service';
import {
  EstadoIncidente,
  ESTADO_INCIDENTE_LABELS,
  CATEGORIAS,
  CategoriaIncidente,
} from '../../../core/models/incidente';

@Component({
  selector: 'app-form-incidente',
  standalone: false,
  templateUrl: './form-incidente.component.html',
  styleUrls: ['./form-incidente.component.scss'],
})
export class FormIncidenteComponent implements OnInit {

  form!:     FormGroup;
  loading   = false;
  guardando = false;
  errorMsg  = '';
  esEdicion = false;
  incidenteId = '';

  // Para modo edición — mostrar el flujo de estados ITIL
  estadoActual: EstadoIncidente | null = null;

  ESTADO_LABELS = ESTADO_INCIDENTE_LABELS;
  CATEGORIAS    = CATEGORIAS;

  prioridades   = ['alta', 'media', 'baja'];
  estadosITIL: EstadoIncidente[] = ['abierto', 'en_proceso', 'resuelto', 'cerrado'];

  // Flujo ITIL de transiciones permitidas
  transicionesITIL: Record<EstadoIncidente, EstadoIncidente[]> = {
    abierto:    ['en_proceso'],
    en_proceso: ['resuelto', 'abierto'],
    resuelto:   ['cerrado',  'en_proceso'],
    cerrado:    [],
  };

  constructor(
    private fb: FormBuilder,
    private incidenteService: IncidenteService,
    private router: Router,
    private route: ActivatedRoute,
  ) {}

  ngOnInit(): void {
    this.buildForm();

    this.incidenteId = this.route.snapshot.paramMap.get('id') || '';
    this.esEdicion   = !!this.incidenteId && this.incidenteId !== 'nuevo';

    if (this.esEdicion) {
      this.cargarIncidente();
    }
  }

  private buildForm(): void {
    this.form = this.fb.group({
      codigo:      ['', [Validators.required, Validators.maxLength(20)]],
      titulo:      ['', [Validators.required, Validators.maxLength(200)]],
      descripcion: [''],
      categoria:   [null],
      prioridad:   ['media', Validators.required],
      estado:      ['abierto'],
      asignado_a:  [null],
      resolucion:  [''],
    });
  }

  private cargarIncidente(): void {
    this.loading = true;
    this.incidenteService.obtener(this.incidenteId).subscribe({
      next: (inc) => {
        this.estadoActual = inc.estado;
        this.form.patchValue({
          codigo:      inc.codigo,
          titulo:      inc.titulo,
          descripcion: inc.descripcion,
          categoria:   inc.categoria,
          prioridad:   inc.prioridad,
          estado:      inc.estado,
          asignado_a:  inc.asignado_a,
          resolucion:  inc.resolucion,
        });
        // Código no editable
        this.form.get('codigo')?.disable();
        this.loading = false;
      },
      error: (err) => {
        this.errorMsg = err.mensaje || 'Error al cargar incidente.';
        this.loading  = false;
      },
    });
  }

  get f() { return this.form.controls; }

  get transicionesDisponibles(): EstadoIncidente[] {
    if (!this.estadoActual) return [];
    return this.transicionesITIL[this.estadoActual] || [];
  }

  cambiarEstadoRapido(nuevoEstado: EstadoIncidente): void {
    if (!this.incidenteId) return;

    this.guardando = true;
    this.incidenteService.actualizar(this.incidenteId, { estado: nuevoEstado }).subscribe({
      next: () => {
        this.guardando    = false;
        this.estadoActual = nuevoEstado;
        this.form.get('estado')?.setValue(nuevoEstado);
      },
      error: (err) => {
        this.guardando = false;
        this.errorMsg  = err.mensaje || 'Error al cambiar estado.';
      },
    });
  }

  onSubmit(): void {
    if (this.form.invalid) {
      this.form.markAllAsTouched();
      return;
    }

    this.guardando = true;
    this.errorMsg  = '';

    const data = this.form.getRawValue();

    const obs = this.esEdicion
      ? this.incidenteService.actualizar(this.incidenteId, data)
      : this.incidenteService.crear(data);

    obs.subscribe({
      next: () => {
        this.guardando = false;
        this.router.navigate(['/incidentes']);
      },
      error: (err) => {
        this.guardando = false;
        this.errorMsg  = err.mensaje || 'Error al guardar incidente.';
      },
    });
  }

  cancelar(): void {
    this.router.navigate(['/incidentes']);
  }

  getEstadoClass(estado: EstadoIncidente): string {
    const clases: Record<EstadoIncidente, string> = {
      abierto:    'estado-abierto',
      en_proceso: 'estado-proceso',
      resuelto:   'estado-resuelto',
      cerrado:    'estado-cerrado',
    };
    return clases[estado] || '';
  }
}
