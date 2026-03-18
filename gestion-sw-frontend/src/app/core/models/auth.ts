export interface LoginRequest {
  username: string;   // email (OAuth2 usa "username")
  password: string;
}

export interface RegisterRequest {
  nombre: string;
  email: string;
  password: string;
  rol?: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  rol: string;
  nombre: string;
  user_id: string;
}

export interface TokenPayload {
  sub: string;       // user_id
  email: string;
  role: string;
  exp: number;
  type: string;
}

export interface ChangePasswordRequest {
  password_actual: string;
  password_nuevo: string;
}
