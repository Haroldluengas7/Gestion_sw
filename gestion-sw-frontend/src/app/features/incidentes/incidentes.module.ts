import { NgModule } from '@angular/core';
import { CommonModule } from '@angular/common';
import { ReactiveFormsModule, FormsModule } from '@angular/forms';
import { RouterModule, Routes } from '@angular/router';

import { ListaIncidentesComponent } from './lista-incidentes/lista-incidentes.component';
import { FormIncidenteComponent } from './form-incidente/form-incidente.component';

const routes: Routes = [
  { path: '',       component: ListaIncidentesComponent },
  { path: 'nuevo',  component: FormIncidenteComponent },
  { path: ':id',    component: FormIncidenteComponent },
];

@NgModule({
  declarations: [ListaIncidentesComponent, FormIncidenteComponent],
  imports: [
    CommonModule,
    ReactiveFormsModule,
    FormsModule,
    RouterModule.forChild(routes),
  ],
})
export class IncidentesModule {}
