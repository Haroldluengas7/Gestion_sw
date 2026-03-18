import { Component, OnInit } from '@angular/core';
import { Router } from '@angular/router';
import { RiesgoService } from '../../../core/services/riesgo.service';
import {
  Riesgo,
  MatrizResumen,
  NivelRiesgo,
  EstadoRiesgo,
  NIVEL_LABELS,
  NIVEL_COLORS,
  ESTADO_LABELS,
} from '../../../core/models/riesgo';

@Component({
  selector: 'app-matriz',
  standalone: false,
  templateUrl: './matriz.component.html',
  styleUrls: ['./matriz.component.scss'],
})
export class MatrizComponent implements OnInit {

  riesgos:  Riesgo[]      = [];
  resumen:  MatrizResumen | null = null;
  loading   = true;
  errorMsg  = '';

  NIVEL_LABELS  = NIVEL_LABELS;
  NIVEL_COLORS  = NIVEL_COLORS;
  ESTADO_LABELS = ESTADO_LABELS;

  // Celdas de la matriz 5x5 (probabilidad × impacto)
  filas = [5, 4, 3, 2, 1];   // probabilidad (Y) de mayor a menor
  cols  = [1, 2, 3, 4, 5];   // impacto (X) de menor a mayor

  constructor(
    private riesgoService: RiesgoService,
    private router: Router,
  ) {}

  ngOnInit(): void {
    this.cargar();
  }

  cargar(): void {
    this.loading = true;

    this.riesgoService.listar().subscribe({
      next: (data) => {
        this.riesgos = data;
        this.calcularResumen(data);
        this.loading = false;
      },
      error: (err) => {
        this.errorMsg = err.mensaje || 'Error al cargar riesgos.';
        this.loading  = false;
      },
    });
  }

  private calcularResumen(riesgos: Riesgo[]): void {
    const resumen: MatrizResumen = {
      total:      riesgos.length,
      por_nivel:  { muy_alto: 0, alto: 0, medio: 0, bajo: 0 },
      por_estado: {
        identificado: 0, en_tratamiento: 0,
        mitigado: 0,     aceptado: 0,
      },
    };

    riesgos.forEach((r) => {
      if (r.nivel_riesgo) resumen.por_nivel[r.nivel_riesgo]++;
      if (r.estado)       resumen.por_estado[r.estado]++;
    });

    this.resumen = resumen;
  }

  // Riesgos que caen en la celda (probabilidad, impacto)
  getRiesgosEnCelda(prob: number, imp: number): Riesgo[] {
    return this.riesgos.filter(
      (r) => r.probabilidad === prob && r.impacto === imp
    );
  }

  // Color de fondo de cada celda según nivel COBIT
  getCeldaColor(prob: number, imp: number): string {
    const score = prob * imp;
    if (score >= 20) return '#fee2e2';  // muy alto
    if (score >= 12) return '#ffedd5';  // alto
    if (score >= 6)  return '#fefce8';  // medio
    return '#f0fdf4';                   // bajo
  }

  getCeldaBorder(prob: number, imp: number): string {
    const score = prob * imp;
    if (score >= 20) return '#fca5a5';
    if (score >= 12) return '#fdba74';
    if (score >= 6)  return '#fde047';
    return '#86efac';
  }

  getNivelCelda(prob: number, imp: number): NivelRiesgo {
    return this.riesgoService.calcularNivel(prob, imp);
  }

  irALista(): void {
    this.router.navigate(['/riesgos']);
  }

  irANuevo(): void {
    this.router.navigate(['/riesgos/nuevo']);
  }

  editarRiesgo(id: string): void {
    this.router.navigate(['/riesgos', id]);
  }

  nivelesOrden: NivelRiesgo[] = ['muy_alto', 'alto', 'medio', 'bajo'];
  estadosOrden: EstadoRiesgo[] = ['identificado', 'en_tratamiento', 'mitigado', 'aceptado'];
}
