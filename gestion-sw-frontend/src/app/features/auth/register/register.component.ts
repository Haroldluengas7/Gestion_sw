import { Component, OnInit } from '@angular/core';
import { FormBuilder, FormGroup, Validators, AbstractControl } from '@angular/forms';
import { Router } from '@angular/router';
import { AuthService } from '../../../core/services/auth.service';

@Component({
  selector: 'app-register',
  standalone: false,
  templateUrl:'./register.component.html',
  styleUrls: ['./register.component.scss'],
})
export class RegisterComponent implements OnInit {

  form!:     FormGroup;
  loading   = false;
  errorMsg  = '';
  showPass  = false;

  // Indicadores de política de contraseña en tiempo real
  policyChecks = {
    length:   false,
    upper:    false,
    number:   false,
    special:  false,
  };

  constructor(
    private fb: FormBuilder,
    private authService: AuthService,
    private router: Router,
  ) {}

  ngOnInit(): void {
    // Si ya está logueado redirigir
    if (this.authService.isLoggedIn()) {
      this.router.navigate(['/dashboard']);
      return;
    }

    this.form = this.fb.group(
      {
        nombre:   ['', [Validators.required, Validators.minLength(2)]],
        email:    ['', [Validators.required, Validators.email]],
        password: ['', [Validators.required, Validators.minLength(10)]],
        confirm:  ['', Validators.required],
      },
      { validators: this.passwordsMatch },
    );

    // Evaluar política en tiempo real
    this.form.get('password')?.valueChanges.subscribe((v: string) => {
      this.policyChecks = {
        length:  v?.length >= 10,
        upper:   /[A-Z]/.test(v),
        number:  /\d/.test(v),
        special: /[!@#$%^&*()_+\-=[\]{}|;':",.<>?/]/.test(v),
      };
    });
  }

  get f() { return this.form.controls; }

  get policyOk(): boolean {
    return Object.values(this.policyChecks).every(Boolean);
  }

  private passwordsMatch(group: AbstractControl) {
    const pass    = group.get('password')?.value;
    const confirm = group.get('confirm')?.value;
    return pass === confirm ? null : { mismatch: true };
  }

  onSubmit(): void {
    if (this.form.invalid) {
      this.form.markAllAsTouched();
      return;
    }

    this.loading  = true;
    this.errorMsg = '';

    const { nombre, email, password } = this.form.value;

    this.authService.register({ nombre, email, password }).subscribe({
      next: () => {
        this.loading = false;
        // Hacer login automático tras registrarse
        this.authService.login({ username: email, password }).subscribe({
          next: () => this.router.navigate(['/dashboard']),
          error: () => this.router.navigate(['/auth/login']),
        });
      },
      error: (err) => {
        this.loading  = false;
        this.errorMsg = err.mensaje || 'Error al registrar usuario.';
      },
    });
  }

  irALogin(): void {
    this.router.navigate(['/auth/login']);
  }
}
