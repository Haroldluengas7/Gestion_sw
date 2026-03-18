import { Component, OnInit } from '@angular/core';
import { Router } from '@angular/router';
import { RiesgoService } from '../../../core/services/riesgo.service';
import { AuthService } from '../../../core/services/auth.service';
import {
  Riesgo,
  NivelRiesgo,
  EstadoRiesgo,
  NIVEL_LABELS,
  NIVEL_COLORS,
  ESTADO_LABELS,
} from '../../../core/models/riesgo';

@Component({
  selector: 'app-lista-riesgos',
  standalone: false,
  templateUrl: './lista-riesgos.component.html',
  styleUrls: ['./lista-riesgos.component.scss'],
})
export class ListaRiesgosComponent implements OnInit {

  riesgos:         Riesgo[] = [];
  riesgosFiltrados: Riesgo[] = [];
  loading          = true;
  errorMsg         = '';
  confirmDeleteId: string | null = null;

  // Filtros
  filtroBusqueda = '';
  filtroNivel:  NivelRiesgo  | '' = '';
  filtroEstado: EstadoRiesgo | '' = '';

  // Permisos
  puedeEditar   = false;
  puedeEliminar = false;

  // Exponer labels/colores al template
  NIVEL_LABELS  = NIVEL_LABELS;
  NIVEL_COLORS  = NIVEL_COLORS;
  ESTADO_LABELS = ESTADO_LABELS;

  nivelesOpciones:  NivelRiesgo[]  = ['muy_alto', 'alto', 'medio', 'bajo'];
  estadosOpciones:  EstadoRiesgo[] = ['identificado', 'en_tratamiento', 'mitigado', 'aceptado'];

  constructor(
    private riesgoService: RiesgoService,
    private authService: AuthService,
    private router: Router,
  ) {}

  ngOnInit(): void {
    this.puedeEditar   = this.authService.hasPermission('write:riesgos');
    this.puedeEliminar = this.authService.hasPermission('*');
    this.cargar();
  }

  cargar(): void {
    this.loading = true;
    this.riesgoService.listar().subscribe({
      next: (data) => {
        this.riesgos         = data;
        this.riesgosFiltrados = data;
        this.loading          = false;
      },
      error: (err) => {
        this.errorMsg = err.mensaje || 'Error al cargar riesgos.';
        this.loading  = false;
      },
    });
  }

  aplicarFiltros(): void {
    const busq  = this.filtroBusqueda.toLowerCase();

    this.riesgosFiltrados = this.riesgos.filter((r) => {
      const coincideBusqueda =
        !busq ||
        r.nombre.toLowerCase().includes(busq) ||
        r.codigo.toLowerCase().includes(busq) ||
        r.amenaza.toLowerCase().includes(busq);

      const coincideNivel  = !this.filtroNivel  || r.nivel_riesgo === this.filtroNivel;
      const coincideEstado = !this.filtroEstado || r.estado === this.filtroEstado;

      return coincideBusqueda && coincideNivel && coincideEstado;
    });
  }

  limpiarFiltros(): void {
    this.filtroBusqueda = '';
    this.filtroNivel    = '';
    this.filtroEstado   = '';
    this.riesgosFiltrados = this.riesgos;
  }

  nuevo(): void {
    this.router.navigate(['/riesgos/nuevo']);
  }

  editar(id: string): void {
    this.router.navigate(['/riesgos', id]);
  }

  verMatriz(): void {
    this.router.navigate(['/riesgos/matriz']);
  }

  confirmarEliminar(id: string): void {
    this.confirmDeleteId = id;
  }

  cancelarEliminar(): void {
    this.confirmDeleteId = null;
  }

  eliminar(): void {
    if (!this.confirmDeleteId) return;

    this.riesgoService.eliminar(this.confirmDeleteId).subscribe({
      next: () => {
        this.confirmDeleteId = null;
        this.cargar();
      },
      error: (err) => {
        this.errorMsg        = err.mensaje || 'Error al eliminar.';
        this.confirmDeleteId = null;
      },
    });
  }

  getNivelColor(nivel: NivelRiesgo): string {
    return NIVEL_COLORS[nivel] || '#888';
  }

  trackById(_: number, r: Riesgo): string { return r.id; }
}
