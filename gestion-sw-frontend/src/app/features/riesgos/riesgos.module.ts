import { NgModule } from '@angular/core';
import { CommonModule } from '@angular/common';
import { ReactiveFormsModule, FormsModule } from '@angular/forms';
import { RouterModule, Routes } from '@angular/router';

import { ListaRiesgosComponent } from './lista-riesgos/lista-riesgos.component';
import { FormRiesgoComponent } from './form-riesgo/form-riesgo.component';
import { MatrizComponent } from './matriz/matriz.component';

const routes: Routes = [
  { path: '',       component: ListaRiesgosComponent },
  { path: 'nuevo',  component: FormRiesgoComponent },
  { path: ':id',    component: FormRiesgoComponent },
  { path: 'matriz', component: MatrizComponent },
];

@NgModule({
  declarations: [
    ListaRiesgosComponent,
    FormRiesgoComponent,
    MatrizComponent,
  ],
  imports: [
    CommonModule,
    ReactiveFormsModule,
    FormsModule,
    RouterModule.forChild(routes),
  ],
})
export class RiesgosModule {}
