import { ComponentFixture, TestBed } from '@angular/core/testing';

import { FormRiesgoComponent } from './form-riesgo.component';

describe('FormRiesgoComponent', () => {
  let component: FormRiesgoComponent;
  let fixture: ComponentFixture<FormRiesgoComponent>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      declarations: [FormRiesgoComponent]
    })
    .compileComponents();

    fixture = TestBed.createComponent(FormRiesgoComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
