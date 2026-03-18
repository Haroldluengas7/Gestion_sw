import { Component, OnInit } from '@angular/core';
import { Router } from '@angular/router';
import { IncidenteService } from '../../../core/services/incidente.service';
import {
  Incidente,
  EstadoIncidente,
  ResumenIncidentes,
  ESTADO_INCIDENTE_LABELS,
  CATEGORIAS,
} from '../../../core/models/incidente';

@Component({
  selector: 'app-lista-incidentes',
  standalone: false,
  templateUrl: './lista-incidentes.component.html',
  styleUrls: ['./lista-incidentes.component.scss'],
})
export class ListaIncidentesComponent implements OnInit {

  incidentes:         Incidente[]          = [];
  incidentesFiltrados: Incidente[]         = [];
  resumen:            ResumenIncidentes | null = null;
  loading             = true;
  loadingResumen      = true;
  errorMsg            = '';
  confirmDeleteId:    string | null        = null;

  // Filtros
  filtroBusqueda  = '';
  filtroEstado:   EstadoIncidente | '' = '';
  filtroPrioridad = '';
  filtroCategoria = '';

  ESTADO_LABELS = ESTADO_INCIDENTE_LABELS;
  CATEGORIAS    = CATEGORIAS;

  estadosOpciones: EstadoIncidente[] = ['abierto', 'en_proceso', 'resuelto', 'cerrado'];
  prioridadesOpciones = ['alta', 'media', 'baja'];

  constructor(
    private incidenteService: IncidenteService,
    private router: Router,
  ) {}

  ngOnInit(): void {
    this.cargarResumen();
    this.cargar();
  }

  cargarResumen(): void {
    this.loadingResumen = true;
    this.incidenteService.obtenerResumen().subscribe({
      next: (data) => {
        this.resumen        = data;
        this.loadingResumen = false;
      },
      error: () => { this.loadingResumen = false; },
    });
  }

  cargar(): void {
    this.loading = true;
    this.incidenteService.listar().subscribe({
      next: (data) => {
        this.incidentes          = data;
        this.incidentesFiltrados = data;
        this.loading             = false;
      },
      error: (err) => {
        this.errorMsg = err.mensaje || 'Error al cargar incidentes.';
        this.loading  = false;
      },
    });
  }

  aplicarFiltros(): void {
    const busq = this.filtroBusqueda.toLowerCase();

    this.incidentesFiltrados = this.incidentes.filter((i) => {
      const coincideBusq =
        !busq ||
        i.titulo.toLowerCase().includes(busq) ||
        i.codigo.toLowerCase().includes(busq) ||
        (i.descripcion || '').toLowerCase().includes(busq);

      const coincideEstado     = !this.filtroEstado    || i.estado === this.filtroEstado;
      const coincidePrioridad  = !this.filtroPrioridad || i.prioridad === this.filtroPrioridad;
      const coincideCategoria  = !this.filtroCategoria || i.categoria === this.filtroCategoria;

      return coincideBusq && coincideEstado && coincidePrioridad && coincideCategoria;
    });
  }

  limpiarFiltros(): void {
    this.filtroBusqueda  = '';
    this.filtroEstado    = '';
    this.filtroPrioridad = '';
    this.filtroCategoria = '';
    this.incidentesFiltrados = this.incidentes;
  }

  nuevo(): void {
    this.router.navigate(['/incidentes/nuevo']);
  }

  editar(id: string): void {
    this.router.navigate(['/incidentes', id]);
  }

  volver(): void {
    this.router.navigate(['/dashboard']);
  }

  confirmarEliminar(id: string, event: Event): void {
    event.stopPropagation();
    this.confirmDeleteId = id;
  }

  cancelarEliminar(): void {
    this.confirmDeleteId = null;
  }

  eliminar(): void {
    if (!this.confirmDeleteId) return;

    this.incidenteService.eliminar(this.confirmDeleteId).subscribe({
      next: () => {
        this.confirmDeleteId = null;
        this.cargar();
        this.cargarResumen();
      },
      error: (err) => {
        this.errorMsg        = err.mensaje || 'Error al eliminar.';
        this.confirmDeleteId = null;
      },
    });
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

  getPrioridadClass(prioridad: string): string {
    const clases: Record<string, string> = {
      alta:  'prioridad-alta',
      media: 'prioridad-media',
      baja:  'prioridad-baja',
    };
    return clases[prioridad] || '';
  }

  formatFecha(iso: string): string {
    return new Date(iso).toLocaleDateString('es-CO', {
      day: '2-digit', month: '2-digit', year: 'numeric',
    });
  }

  trackById(_: number, i: Incidente): string { return i.id; }
}
