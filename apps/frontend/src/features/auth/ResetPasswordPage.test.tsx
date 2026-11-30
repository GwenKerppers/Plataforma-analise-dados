import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes, useLocation } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { ApiError } from "../../api/errors";
import { authApi } from "./api";
import { ResetPasswordPage } from "./ResetPasswordPage";

vi.mock("./api", () => ({
  authApi: { requestPasswordReset: vi.fn(), confirmPasswordReset: vi.fn() },
}));

const NEW_PASSWORD = "nova-senha-bem-longa-456";

function HashProbe() {
  return <p data-testid="hash">{useLocation().hash}</p>;
}

function setup(entry: string) {
  render(
    <MemoryRouter initialEntries={[entry]}>
      <Routes>
        <Route
          path="/reset-password"
          element={
            <>
              <ResetPasswordPage />
              <HashProbe />
            </>
          }
        />
        <Route path="/forgot-password" element={<p>Tela de recuperação</p>} />
        <Route path="/login" element={<p>Tela de login</p>} />
      </Routes>
    </MemoryRouter>,
  );
  return userEvent.setup();
}

async function fillAndSubmit(user: ReturnType<typeof userEvent.setup>, confirm = NEW_PASSWORD) {
  await user.type(screen.getByLabelText("Nova senha"), NEW_PASSWORD);
  await user.type(screen.getByLabelText("Confirmar nova senha"), confirm);
  await user.click(screen.getByRole("button", { name: "Redefinir senha" }));
}

beforeEach(() => vi.resetAllMocks());

describe("ResetPasswordPage", () => {
  it("sem token no endereço, mostra link inválido e oferece pedir outro", async () => {
    const user = setup("/reset-password");
    expect(screen.getByRole("heading", { name: "Link inválido ou expirado" })).toBeInTheDocument();
    await user.click(screen.getByRole("link", { name: "Solicitar um novo link" }));
    expect(await screen.findByText("Tela de recuperação")).toBeInTheDocument();
  });

  it("remove o token da barra de endereço", async () => {
    setup("/reset-password#token=abc123");
    await waitFor(() => expect(screen.getByTestId("hash")).toBeEmptyDOMElement());
    expect(screen.getByLabelText("Nova senha")).toBeInTheDocument();
  });

  it("redefine a senha enviando o token do endereço", async () => {
    vi.mocked(authApi.confirmPasswordReset).mockResolvedValue(undefined);
    const user = setup("/reset-password#token=abc123");
    await fillAndSubmit(user);

    await waitFor(() =>
      expect(authApi.confirmPasswordReset).toHaveBeenCalledWith({
        token: "abc123",
        new_password: NEW_PASSWORD,
      }),
    );
    expect(await screen.findByText("Senha redefinida")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Ir para entrar" })).toBeInTheDocument();
  });

  it("avisa quando as senhas não coincidem, sem chamar a API", async () => {
    const user = setup("/reset-password#token=abc123");
    await fillAndSubmit(user, "outra-senha-bem-longa-789");

    expect(await screen.findByText("As senhas não coincidem.")).toBeInTheDocument();
    expect(authApi.confirmPasswordReset).not.toHaveBeenCalled();
  });

  it("mostra link inválido quando o servidor recusa o token", async () => {
    vi.mocked(authApi.confirmPasswordReset).mockRejectedValue(
      new ApiError({ status: 400, code: "invalid_reset_token", message: "x" }),
    );
    const user = setup("/reset-password#token=abc123");
    await fillAndSubmit(user);

    expect(
      await screen.findByRole("heading", { name: "Link inválido ou expirado" }),
    ).toBeInTheDocument();
  });

  it("mostra alerta em erro inesperado e mantém o formulário", async () => {
    vi.mocked(authApi.confirmPasswordReset).mockRejectedValue(new Error("falha"));
    const user = setup("/reset-password#token=abc123");
    await fillAndSubmit(user);

    expect(await screen.findByRole("alert")).toHaveTextContent("Ocorreu um erro inesperado");
    expect(screen.getByLabelText("Nova senha")).toBeInTheDocument();
  });
});
