import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { apiFetch, refreshSession, setUnauthorizedHandler, tokenStore } from "./client";
import { ApiError } from "./errors";

const json = (status: number, body: unknown) =>
  new Response(JSON.stringify(body), {
    status,
    headers: { "content-type": "application/json" },
  });

const fetchMock = vi.fn();

function authHeader(init?: RequestInit): string | null {
  return new Headers(init?.headers).get("Authorization");
}

beforeEach(() => {
  vi.stubGlobal("fetch", fetchMock);
  tokenStore.clear();
  setUnauthorizedHandler(null);
});

afterEach(() => {
  fetchMock.mockReset();
  vi.unstubAllGlobals();
});

describe("apiFetch", () => {
  it("envia o access token e os cookies", async () => {
    tokenStore.set("abc");
    fetchMock.mockResolvedValueOnce(json(200, { ok: true }));

    await apiFetch("/users/me");

    const [url, init] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(url).toContain("/users/me");
    expect(init.credentials).toBe("include");
    expect(authHeader(init)).toBe("Bearer abc");
  });

  it("define Content-Type JSON quando há corpo", async () => {
    fetchMock.mockResolvedValueOnce(json(200, {}));
    await apiFetch("/auth/login", { method: "POST", body: JSON.stringify({ a: 1 }) });
    const [, init] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(new Headers(init.headers).get("Content-Type")).toBe("application/json");
  });

  it("renova a sessão em 401 e repete a requisição", async () => {
    let refreshCalls = 0;
    fetchMock.mockImplementation(async (url: string, init?: RequestInit) => {
      if (url.endsWith("/auth/refresh")) {
        refreshCalls += 1;
        return json(200, { access_token: "novo", token_type: "bearer", expires_in: 900 });
      }
      return authHeader(init) === "Bearer novo" ? json(200, { id: "1" }) : json(401, {});
    });

    await expect(apiFetch("/users/me")).resolves.toEqual({ id: "1" });
    expect(refreshCalls).toBe(1);
    expect(tokenStore.get()).toBe("novo");
  });

  it("faz uma única renovação para várias requisições simultâneas", async () => {
    let refreshCalls = 0;
    fetchMock.mockImplementation(async (url: string, init?: RequestInit) => {
      if (url.endsWith("/auth/refresh")) {
        refreshCalls += 1;
        await new Promise((resolve) => setTimeout(resolve, 10));
        return json(200, { access_token: "novo", token_type: "bearer", expires_in: 900 });
      }
      return authHeader(init) === "Bearer novo" ? json(200, { ok: true }) : json(401, {});
    });

    await Promise.all([apiFetch("/users/me"), apiFetch("/users/me/sessions"), apiFetch("/x")]);
    expect(refreshCalls).toBe(1);
  });

  it("falha com 401, limpa o token e avisa a camada de autenticação se a renovação falha", async () => {
    const onUnauthorized = vi.fn();
    setUnauthorizedHandler(onUnauthorized);
    tokenStore.set("velho");
    fetchMock.mockResolvedValue(json(401, { code: "unauthorized", detail: "Sessão inválida." }));

    await expect(apiFetch("/users/me")).rejects.toMatchObject({ status: 401 });
    expect(tokenStore.get()).toBeNull();
    expect(onUnauthorized).toHaveBeenCalledTimes(1);
  });

  it("não tenta renovar quando o 401 vem de uma rota de autenticação", async () => {
    fetchMock.mockResolvedValue(json(401, { code: "unauthorized", detail: "Credenciais inválidas." }));

    await expect(apiFetch("/auth/login", { method: "POST", body: "{}" })).rejects.toMatchObject({
      code: "unauthorized",
    });
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });

  it("converte Problem Details em ApiError", async () => {
    fetchMock.mockResolvedValueOnce(
      json(422, {
        code: "validation_error",
        detail: "Um ou mais campos são inválidos.",
        request_id: "req-9",
        errors: [{ loc: ["body", "email"], msg: "inválido", type: "value_error" }],
      }),
    );

    const error = await apiFetch("/auth/register", { method: "POST", body: "{}" }).catch(
      (e: unknown) => e,
    );
    expect(error).toBeInstanceOf(ApiError);
    const apiError = error as ApiError;
    expect(apiError.status).toBe(422);
    expect(apiError.code).toBe("validation_error");
    expect(apiError.requestId).toBe("req-9");
    expect(apiError.fieldErrors).toHaveLength(1);
  });

  it("usa mensagem genérica quando a resposta de erro não é JSON", async () => {
    fetchMock.mockResolvedValueOnce(new Response("<html>502</html>", { status: 502 }));
    await expect(apiFetch("/x")).rejects.toMatchObject({ status: 502, code: "http_502" });
  });

  it("converte falha de rede em ApiError", async () => {
    fetchMock.mockRejectedValueOnce(new TypeError("Failed to fetch"));
    await expect(apiFetch("/x")).rejects.toMatchObject({ status: 0, code: "network_error" });
  });

  it("devolve undefined em 204", async () => {
    fetchMock.mockResolvedValueOnce(new Response(null, { status: 204 }));
    await expect(apiFetch("/auth/logout", { method: "POST" })).resolves.toBeUndefined();
  });
});

describe("refreshSession", () => {
  it("devolve false e limpa o token quando a renovação é recusada", async () => {
    tokenStore.set("velho");
    fetchMock.mockResolvedValueOnce(json(401, {}));
    await expect(refreshSession()).resolves.toBe(false);
    expect(tokenStore.get()).toBeNull();
  });
});
