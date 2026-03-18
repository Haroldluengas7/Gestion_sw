import { ComponentFixture, TestBed } from '@angular/core/testing';

import { FormIncidenteComponent } from './form-incidente.component';

describe('FormIncidenteComponent', () => {
  let component: FormIncidenteComponent;
  let fixture: ComponentFixture<FormIncidenteComponent>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      declarations: [FormIncidenteComponent]
    })
    .compileComponents();

    fixture = TestBed.createComponent(FormIncidenteComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
