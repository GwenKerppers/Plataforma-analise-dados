import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { StrictMode } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { setUnauthorizedHandler, tokenStore } from "../../api/client";
import { AuthProvider } from "./AuthProvider";
import { useAuth } from "./AuthContext";

const json = (status: number, body: unknown) =>
  new Response(JSON.stringify(body), {
    status,
    headers: { "content-type": "application/json" },
  });

const ME = {
  id: "1",
  email: "ana@exemplo.com",
  full_name: "Ana",
  created_at: "2026-01-01T00:00:00Z",
};
const TOKEN = { access_token: "tok", token_type: "bearer", expires_in: 900 };

const fetchMock = vi.fn();

function callsTo(suffix: string): number {
  return fetchMock.mock.calls.filter(([url]) => String(url).endsWith(suffix)).length;
}

function Probe() {
  const { status, user, logout } = useAuth();
  return (
    <div>
      <p data-testid="status">{status}</p>
      <p>{user?.email}</p>
      <button type="button" onClick={() => void logout()}>
        sair
      </button>
    </div>
  );
}

function renderProvider({ strict = false } = {}) {
  const tree = (
    <QueryClientProvider client={new QueryClient()}>
      <AuthProvider>
        <Probe />
      </AuthProvider>
    </QueryClientProvider>
  );
  return render(strict ? <StrictMode>{tree}</StrictMode> : tree);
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

describe("AuthProvider", () => {
  it("restaura a sessão ao abrir o app", async () => {
    fetchMock.mockImplementation(async (url: string) =>
      url.endsWith("/auth/refresh") ? json(200, TOKEN) : json(200, ME),
    );
    renderProvider();

    expect(await screen.findByText("ana@exemplo.com")).toBeInTheDocument();
    expect(screen.getByTestId("status")).toHaveTextContent("authenticated");
  });

  it("fica anônimo quando não há sessão para restaurar", async () => {
    fetchMock.mockResolvedValue(json(401, { code: "unauthorized", detail: "Sessão ausente." }));
    renderProvider();

    await waitFor(() => expect(screen.getByTestId("status")).toHaveTextContent("anonymous"));
  });

  it("faz uma única renovação mesmo com o duplo efeito do StrictMode", async () => {
    fetchMock.mockImplementation(async (url: string) =>
      url.endsWith("/auth/refresh") ? json(200, TOKEN) : json(200, ME),
    );
    renderProvider({ strict: true });

    expect(await screen.findByText("ana@exemplo.com")).toBeInTheDocument();
    expect(callsTo("/auth/refresh")).toBe(1);
  });

  it("encerra a sessão localmente ao sair, mesmo que a API falhe", async () => {
    fetchMock.mockImplementation(async (url: string) => {
      if (url.endsWith("/auth/refresh")) return json(200, TOKEN);
      if (url.endsWith("/auth/logout")) return json(500, { code: "internal_error" });
      return json(200, ME);
    });
    renderProvider();
    await screen.findByText("ana@exemplo.com");

    fireEvent.click(screen.getByRole("button", { name: "sair" }));

    await waitFor(() => expect(screen.getByTestId("status")).toHaveTextContent("anonymous"));
    expect(tokenStore.get()).toBeNull();
    expect(callsTo("/auth/logout")).toBe(1);
  });
});
