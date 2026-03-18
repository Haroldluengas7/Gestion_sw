import { Component, OnInit } from '@angular/core';
import { Router, NavigationEnd } from '@angular/router';
import { filter } from 'rxjs';
import { AuthService } from './core/services/auth.service';

@Component({
  selector: 'app-root',
  standalone: false,
  templateUrl: './app.component.html',
  styleUrls: ['./app.component.scss'],
})
export class AppComponent implements OnInit {

  esRutaPublica = false;

  rutasPublicas = ['/auth/login', '/auth/register'];

  constructor(
    private router: Router,
    private authService: AuthService,
  ) {}

  ngOnInit(): void {
    // Detectar si estamos en ruta pública para ocultar la navbar
    this.router.events
      .pipe(filter((e) => e instanceof NavigationEnd))
      .subscribe((e: any) => {
        this.esRutaPublica = this.rutasPublicas.some((r) =>
          e.urlAfterRedirects.startsWith(r)
        );
      });
  }
}
