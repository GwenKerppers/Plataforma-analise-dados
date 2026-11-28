import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";

import { ApiError } from "../../api/errors";
import { AuthContext, type AuthContextValue } from "./AuthContext";
import { RegisterPage } from "./RegisterPage";

const PASSWORD = "senha-bem-longa-123";

function setup(register: AuthContextValue["register"] = vi.fn().mockResolvedValue(undefined)) {
  const value: AuthContextValue = {
    status: "anonymous",
    user: null,
    login: vi.fn(),
    register,
    logout: vi.fn(),
  };
  render(
    <AuthContext.Provider value={value}>
      <MemoryRouter initialEntries={["/register"]}>
        <Routes>
          <Route path="/register" element={<RegisterPage />} />
          <Route path="/" element={<p>Painel</p>} />
        </Routes>
      </MemoryRouter>
    </AuthContext.Provider>,
  );
  return { register, user: userEvent.setup() };
}

async function fillForm(
  user: ReturnType<typeof userEvent.setup>,
  overrides: Partial<Record<"name" | "email" | "password" | "confirm", string>> = {},
) {
  await user.type(screen.getByLabelText("Nome"), overrides.name ?? "Ana Souza");
  await user.type(screen.getByLabelText("E-mail"), overrides.email ?? "ana@exemplo.com");
  await user.type(screen.getByLabelText("Senha"), overrides.password ?? PASSWORD);
  await user.type(screen.getByLabelText("Confirmar senha"), overrides.confirm ?? PASSWORD);
}

const submit = (user: ReturnType<typeof userEvent.setup>) =>
  user.click(screen.getByRole("button", { name: "Criar conta" }));

describe("RegisterPage", () => {
  it("cadastra e vai para o painel", async () => {
    const { register, user } = setup();
    await fillForm(user);
    await submit(user);

    await waitFor(() =>
      expect(register).toHaveBeenCalledWith({
        email: "ana@exemplo.com",
        password: PASSWORD,
        full_name: "Ana Souza",
      }),
    );
    expect(await screen.findByText("Painel")).toBeInTheDocument();
  });

  it("não envia a confirmação de senha para a API", async () => {
    const { register, user } = setup();
    await fillForm(user);
    await submit(user);

    await waitFor(() => expect(register).toHaveBeenCalled());
    const payload = (register as ReturnType<typeof vi.fn>).mock.calls[0][0] as Record<string, unknown>;
    expect(payload).not.toHaveProperty("confirmPassword");
  });

  it("avisa quando as senhas não coincidem", async () => {
    const { register, user } = setup();
    await fillForm(user, { confirm: "outra-senha-bem-longa" });
    await submit(user);

    expect(await screen.findByText("As senhas não coincidem.")).toBeInTheDocument();
    expect(register).not.toHaveBeenCalled();
  });

  it("avisa quando a senha é curta", async () => {
    const { register, user } = setup();
    await fillForm(user, { password: "curta", confirm: "curta" });
    await submit(user);

    expect(await screen.findByText("A senha deve ter pelo menos 12 caracteres.")).toBeInTheDocument();
    expect(register).not.toHaveBeenCalled();
  });

  it("marca o campo e-mail quando ele já está cadastrado (409)", async () => {
    const register = vi.fn().mockRejectedValue(
      new ApiError({ status: 409, code: "conflict", message: "E-mail já cadastrado." }),
    );
    const { user } = setup(register);
    await fillForm(user);
    await submit(user);

    expect(await screen.findByText("Este e-mail já está cadastrado.")).toBeInTheDocument();
    expect(screen.getByLabelText("E-mail")).toHaveAttribute("aria-invalid", "true");
    expect(screen.queryByText("Painel")).not.toBeInTheDocument();
  });

  it("traduz erros de campo devolvidos pelo servidor", async () => {
    const register = vi.fn().mockRejectedValue(
      new ApiError({
        status: 422,
        code: "validation_error",
        message: "Um ou mais campos são inválidos.",
        fieldErrors: [
          { loc: ["body", "password"], msg: "String should have at least 12 characters", type: "string_too_short" },
        ],
      }),
    );
    const { user } = setup(register);
    await fillForm(user);
    await submit(user);

    expect(await screen.findByText("Valor muito curto.")).toBeInTheDocument();
    expect(screen.getByLabelText("Senha")).toHaveAttribute("aria-invalid", "true");
  });

  it("mostra alerta para erros inesperados", async () => {
    const register = vi.fn().mockRejectedValue(new Error("falha qualquer"));
    const { user } = setup(register);
    await fillForm(user);
    await submit(user);

    expect(await screen.findByRole("alert")).toHaveTextContent("Ocorreu um erro inesperado");
  });
});
