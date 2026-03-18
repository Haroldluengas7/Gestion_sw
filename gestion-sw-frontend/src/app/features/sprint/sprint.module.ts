import { NgModule } from '@angular/core';
import { CommonModule } from '@angular/common';
import { ReactiveFormsModule, FormsModule } from '@angular/forms';
import { RouterModule, Routes } from '@angular/router';

import { KanbanComponent } from './kanban/kanban.component';
import { ListaTareasComponent } from './lista-tareas/lista-tareas.component';
import { FormTareaComponent } from './form-tarea/form-tarea.component';

const routes: Routes = [
  { path: '',             component: KanbanComponent },
  { path: 'tareas',       component: ListaTareasComponent },
  { path: 'tareas/nueva', component: FormTareaComponent },
  { path: 'tareas/:id',   component: FormTareaComponent },
];

@NgModule({
  declarations: [
    KanbanComponent,
    ListaTareasComponent,
    FormTareaComponent,
  ],
  imports: [
    CommonModule,
    ReactiveFormsModule,
    FormsModule,
    RouterModule.forChild(routes),
  ],
})
export class SprintModule {}
