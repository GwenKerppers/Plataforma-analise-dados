/**
 * ATENÇÃO: PLACEHOLDER escrito à mão, com o formato que o openapi-typescript gera.
 * Substitua pelo arquivo REAL executando, com o backend no ar:
 *
 *   npm run generate:api
 *
 * e faça commit do resultado. Nunca edite este arquivo depois de gerado (ADR-005).
 */
export interface components {
  schemas: {
    LoginIn: { email: string; password: string };
    RegisterIn: { email: string; password: string; full_name: string };
    SessionOut: {
      id: string;
      user_agent: string | null;
      last_active_at: string;
      expires_at: string;
    };
    TokenOut: { access_token: string; token_type: string; expires_in: number };
    UserOut: { id: string; email: string; full_name: string; created_at: string };
  };
}
