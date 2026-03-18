import { Component, OnInit } from '@angular/core';
import { FormBuilder, FormGroup, Validators } from '@angular/forms';
import { ActivatedRoute, Router } from '@angular/router';
import { RiesgoService } from '../../../core/services/riesgo.service';
import {
  NivelRiesgo,
  EstadoRiesgo,
  NIVEL_LABELS,
  NIVEL_COLORS,
  ESTADO_LABELS,
} from '../../../core/models/riesgo';

@Component({
  selector: 'app-form-riesgo',
  standalone: false,
  templateUrl: './form-riesgo.component.html',
  styleUrls: ['./form-riesgo.component.scss'],
})
export class FormRiesgoComponent implements OnInit {

  form!: FormGroup;
  loading   = false;
  guardando = false;
  errorMsg  = '';
  esEdicion = false;
  riesgoId  = '';

  // Preview del nivel calculado en tiempo real
  nivelPreview: NivelRiesgo | null = null;

  NIVEL_LABELS  = NIVEL_LABELS;
  NIVEL_COLORS  = NIVEL_COLORS;
  ESTADO_LABELS = ESTADO_LABELS;

  estadosOpciones: EstadoRiesgo[] = [
    'identificado', 'en_tratamiento', 'mitigado', 'aceptado'
  ];

  escala = [1, 2, 3, 4, 5];

  constructor(
    private fb: FormBuilder,
    private riesgoService: RiesgoService,
    private router: Router,
    private route: ActivatedRoute,
  ) {}

  ngOnInit(): void {
    this.buildForm();

    this.riesgoId = this.route.snapshot.paramMap.get('id') || '';
    this.esEdicion = !!this.riesgoId && this.riesgoId !== 'nuevo';

    if (this.esEdicion) {
      this.cargarRiesgo();
    }

    // Recalcular nivel en tiempo real cuando cambia P o I
    this.form.get('probabilidad')?.valueChanges.subscribe(() => this.actualizarNivel());
    this.form.get('impacto')?.valueChanges.subscribe(() => this.actualizarNivel());
  }

  private buildForm(): void {
    this.form = this.fb.group({
      codigo:           ['', [Validators.required, Validators.maxLength(20)]],
      nombre:           ['', [Validators.required, Validators.maxLength(200)]],
      descripcion:      [''],
      activo_afectado:  [''],
      amenaza:          ['', Validators.required],
      vulnerabilidad:   ['', Validators.required],
      probabilidad:     [3, [Validators.required, Validators.min(1), Validators.max(5)]],
      impacto:          [3, [Validators.required, Validators.min(1), Validators.max(5)]],
      control_aplicado: [''],
      estado:           ['identificado'],
    });
  }

  private cargarRiesgo(): void {
    this.loading = true;
    this.riesgoService.obtener(this.riesgoId).subscribe({
      next: (r) => {
        this.form.patchValue({
          codigo:           r.codigo,
          nombre:           r.nombre,
          descripcion:      r.descripcion,
          activo_afectado:  r.activo_afectado,
          amenaza:          r.amenaza,
          vulnerabilidad:   r.vulnerabilidad,
          probabilidad:     r.probabilidad,
          impacto:          r.impacto,
          control_aplicado: r.control_aplicado,
          estado:           r.estado,
        });
        // El código no se edita
        this.form.get('codigo')?.disable();
        this.actualizarNivel();
        this.loading = false;
      },
      error: (err) => {
        this.errorMsg = err.mensaje || 'Error al cargar riesgo.';
        this.loading  = false;
      },
    });
  }

  actualizarNivel(): void {
    const p = this.form.get('probabilidad')?.value;
    const i = this.form.get('impacto')?.value;
    if (p && i) {
      this.nivelPreview = this.riesgoService.calcularNivel(p, i);
    }
  }

  get f() { return this.form.controls; }

  get scorePreview(): number {
    const p = this.form.get('probabilidad')?.value || 0;
    const i = this.form.get('impacto')?.value || 0;
    return p * i;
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
      ? this.riesgoService.actualizar(this.riesgoId, data)
      : this.riesgoService.crear(data);

    obs.subscribe({
      next: () => {
        this.guardando = false;
        this.router.navigate(['/riesgos']);
      },
      error: (err) => {
        this.guardando = false;
        this.errorMsg  = err.mensaje || 'Error al guardar riesgo.';
      },
    });
  }

  cancelar(): void {
    this.router.navigate(['/riesgos']);
  }
}
