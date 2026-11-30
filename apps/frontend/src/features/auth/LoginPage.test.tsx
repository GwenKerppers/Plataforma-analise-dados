import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";

import { ApiError } from "../../api/errors";
import { AuthContext, type AuthContextValue, type AuthStatus } from "./AuthContext";
import { LoginPage } from "./LoginPage";

function setup(options: { status?: AuthStatus; login?: AuthContextValue["login"] } = {}) {
  const login = options.login ?? vi.fn().mockResolvedValue(undefined);
  const value: AuthContextValue = {
    status: options.status ?? "anonymous",
    user: null,
    login,
    register: vi.fn(),
    logout: vi.fn(),
  };
  render(
    <AuthContext.Provider value={value}>
      <MemoryRouter initialEntries={["/login"]}>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<p>Tela de cadastro</p>} />
          <Route path="/forgot-password" element={<p>Tela de recuperação</p>} />
          <Route path="/" element={<p>Painel</p>} />
        </Routes>
      </MemoryRouter>
    </AuthContext.Provider>,
  );
  return { login, user: userEvent.setup() };
}

async function fill(user: ReturnType<typeof userEvent.setup>, email: string, password: string) {
  await user.type(screen.getByLabelText("E-mail"), email);
  await user.type(screen.getByLabelText("Senha"), password);
}

describe("LoginPage", () => {
  it("mostra erros de validação sem chamar a API", async () => {
    const { login, user } = setup();
    await user.click(screen.getByRole("button", { name: "Entrar" }));

    expect(await screen.findByText("Informe um e-mail válido.")).toBeInTheDocument();
    expect(screen.getByText("Informe a senha.")).toBeInTheDocument();
    expect(screen.getByLabelText("E-mail")).toHaveAttribute("aria-invalid", "true");
    expect(login).not.toHaveBeenCalled();
  });

  it("entra e vai para o painel", async () => {
    const { login, user } = setup();
    await fill(user, "ana@exemplo.com", "senha-bem-longa-123");
    await user.click(screen.getByRole("button", { name: "Entrar" }));

    await waitFor(() => expect(login).toHaveBeenCalledWith("ana@exemplo.com", "senha-bem-longa-123"));
    expect(await screen.findByText("Painel")).toBeInTheDocument();
  });

  it("mostra a mensagem do servidor quando as credenciais são inválidas", async () => {
    const login = vi.fn().mockRejectedValue(
      new ApiError({ status: 401, code: "unauthorized", message: "Credenciais inválidas." }),
    );
    const { user } = setup({ login });
    await fill(user, "ana@exemplo.com", "errada-errada-123");
    await user.click(screen.getByRole("button", { name: "Entrar" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("Credenciais inválidas.");
    expect(screen.queryByText("Painel")).not.toBeInTheDocument();
  });

  it("avisa quando há muitas tentativas (429)", async () => {
    const login = vi.fn().mockRejectedValue(
      new ApiError({ status: 429, code: "rate_limited", message: "Muitas tentativas." }),
    );
    const { user } = setup({ login });
    await fill(user, "ana@exemplo.com", "senha-bem-longa-123");
    await user.click(screen.getByRole("button", { name: "Entrar" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("Muitas tentativas");
  });

  it("mostra o código de suporte em erro do servidor", async () => {
    const login = vi.fn().mockRejectedValue(
      new ApiError({ status: 500, code: "internal_error", message: "x", requestId: "req-42" }),
    );
    const { user } = setup({ login });
    await fill(user, "ana@exemplo.com", "senha-bem-longa-123");
    await user.click(screen.getByRole("button", { name: "Entrar" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("req-42");
  });

  it("redireciona quem já está autenticado", () => {
    setup({ status: "authenticated" });
    expect(screen.getByText("Painel")).toBeInTheDocument();
  });

  it("tem link para o cadastro", async () => {
    const { user } = setup();
    await user.click(screen.getByRole("link", { name: "Criar conta" }));
    expect(await screen.findByText("Tela de cadastro")).toBeInTheDocument();
  });

  it("tem link para recuperar a senha", async () => {
    const { user } = setup();
    await user.click(screen.getByRole("link", { name: "Esqueci minha senha" }));
    expect(await screen.findByText("Tela de recuperação")).toBeInTheDocument();
  });
});
