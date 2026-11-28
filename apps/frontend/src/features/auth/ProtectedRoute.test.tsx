import { render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";

import type { UserOut } from "../../api/types";
import { AuthContext, type AuthContextValue, type AuthStatus } from "./AuthContext";
import { ProtectedRoute } from "./ProtectedRoute";

const user: UserOut = {
  id: "1",
  email: "ana@exemplo.com",
  full_name: "Ana",
  created_at: "2026-01-01T00:00:00Z",
};

function renderAt(status: AuthStatus) {
  const value: AuthContextValue = {
    status,
    user: status === "authenticated" ? user : null,
    login: vi.fn(),
    register: vi.fn(),
    logout: vi.fn(),
  };
  return render(
    <AuthContext.Provider value={value}>
      <MemoryRouter initialEntries={["/privado"]}>
        <Routes>
          <Route path="/login" element={<p>Tela de login</p>} />
          <Route element={<ProtectedRoute />}>
            <Route path="/privado" element={<p>Conteúdo privado</p>} />
          </Route>
        </Routes>
      </MemoryRouter>
    </AuthContext.Provider>,
  );
}

describe("ProtectedRoute", () => {
  it("mostra o conteúdo para usuário autenticado", () => {
    renderAt("authenticated");
    expect(screen.getByText("Conteúdo privado")).toBeInTheDocument();
  });

  it("redireciona para o login quando anônimo", () => {
    renderAt("anonymous");
    expect(screen.getByText("Tela de login")).toBeInTheDocument();
    expect(screen.queryByText("Conteúdo privado")).not.toBeInTheDocument();
  });

  it("mostra um estado de carregamento enquanto a sessão é restaurada", () => {
    renderAt("loading");
    expect(screen.getByRole("status")).toBeInTheDocument();
    expect(screen.queryByText("Conteúdo privado")).not.toBeInTheDocument();
    expect(screen.queryByText("Tela de login")).not.toBeInTheDocument();
  });
});
