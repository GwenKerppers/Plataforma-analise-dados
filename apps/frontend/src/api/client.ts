import { ApiError } from "./errors";
import type { TokenOut } from "./types";

const API_BASE: string = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api/v1";

// O access token vive só em memória (ADR-002): some ao recarregar a página e é
// recuperado pela renovação com o cookie HttpOnly. Nunca vai para localStorage.
let accessToken: string | null = null;

export const tokenStore = {
  get: (): string | null => accessToken,
  set: (token: string): void => {
    accessToken = token;
  },
  clear: (): void => {
    accessToken = null;
  },
};

type UnauthorizedHandler = () => void;
let unauthorizedHandler: UnauthorizedHandler | null = null;

/** A camada de autenticação registra aqui o que fazer quando a sessão não puder ser renovada. */
export function setUnauthorizedHandler(handler: UnauthorizedHandler | null): void {
  unauthorizedHandler = handler;
}

// Uma única renovação por vez. O backend trata o reuso de um refresh token já rotacionado
// como roubo e derruba a sessão (ADR-009): duas renovações simultâneas deslogariam o usuário.
let refreshInFlight: Promise<boolean> | null = null;

async function performRefresh(): Promise<boolean> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE}/auth/refresh`, { method: "POST", credentials: "include" });
  } catch {
    return false;
  }
  if (!response.ok) {
    accessToken = null;
    return false;
  }
  const data = (await response.json()) as TokenOut;
  accessToken = data.access_token;
  return true;
}

export function refreshSession(): Promise<boolean> {
  refreshInFlight ??= performRefresh().finally(() => {
    refreshInFlight = null;
  });
  return refreshInFlight;
}

interface ApiFetchInit extends Omit<RequestInit, "headers"> {
  headers?: Record<string, string>;
}

function buildRequest(path: string, init: ApiFetchInit): [string, RequestInit] {
  const headers = new Headers(init.headers);
  if (typeof init.body === "string" && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  if (accessToken) headers.set("Authorization", `Bearer ${accessToken}`);
  return [`${API_BASE}${path}`, { ...init, headers, credentials: "include" }];
}

async function send(path: string, init: ApiFetchInit): Promise<Response> {
  try {
    return await fetch(...buildRequest(path, init));
  } catch {
    throw ApiError.network();
  }
}

/** Chamada à API. Em 401, tenta renovar a sessão uma vez e repete a requisição. */
export async function apiFetch<T>(path: string, init: ApiFetchInit = {}): Promise<T> {
  let response = await send(path, init);

  // As próprias rotas de autenticação não passam pela renovação automática.
  if (response.status === 401 && !path.startsWith("/auth/")) {
    if (await refreshSession()) {
      response = await send(path, init);
    }
    if (response.status === 401) {
      tokenStore.clear();
      unauthorizedHandler?.();
    }
  }

  if (!response.ok) throw await ApiError.fromResponse(response);
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}
