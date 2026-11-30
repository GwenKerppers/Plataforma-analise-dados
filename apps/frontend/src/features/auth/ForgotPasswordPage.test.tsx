import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { ApiError } from "../../api/errors";
import { authApi } from "./api";
import { ForgotPasswordPage } from "./ForgotPasswordPage";

vi.mock("./api", () => ({
  authApi: { requestPasswordReset: vi.fn(), confirmPasswordReset: vi.fn() },
}));

function setup() {
  render(
    <MemoryRouter initialEntries={["/forgot-password"]}>
      <Routes>
        <Route path="/forgot-password" element={<ForgotPasswordPage />} />
        <Route path="/login" element={<p>Tela de login</p>} />
      </Routes>
    </MemoryRouter>,
  );
  return userEvent.setup();
}

beforeEach(() => vi.resetAllMocks());

describe("ForgotPasswordPage", () => {
  it("valida o e-mail sem chamar a API", async () => {
    const user = setup();
    await user.type(screen.getByLabelText("E-mail"), "nao-e-email");
    await user.click(screen.getByRole("button", { name: "Enviar link" }));

    expect(await screen.findByText("Informe um e-mail válido.")).toBeInTheDocument();
    expect(authApi.requestPasswordReset).not.toHaveBeenCalled();
  });

  it("pede o link e mostra uma confirmação genérica", async () => {
    vi.mocked(authApi.requestPasswordReset).mockResolvedValue({ message: "ok" });
    const user = setup();
    await user.type(screen.getByLabelText("E-mail"), "ana@exemplo.com");
    await user.click(screen.getByRole("button", { name: "Enviar link" }));

    await waitFor(() =>
      expect(authApi.requestPasswordReset).toHaveBeenCalledWith({ email: "ana@exemplo.com" }),
    );
    expect(
      await screen.findByText(/Se o e-mail informado estiver cadastrado/),
    ).toBeInTheDocument();
  });

  it("avisa quando há muitas tentativas (429)", async () => {
    vi.mocked(authApi.requestPasswordReset).mockRejectedValue(
      new ApiError({ status: 429, code: "rate_limited", message: "x" }),
    );
    const user = setup();
    await user.type(screen.getByLabelText("E-mail"), "ana@exemplo.com");
    await user.click(screen.getByRole("button", { name: "Enviar link" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("Muitas tentativas");
  });

  it("tem link para voltar ao login", async () => {
    const user = setup();
    await user.click(screen.getByRole("link", { name: "Voltar para entrar" }));
    expect(await screen.findByText("Tela de login")).toBeInTheDocument();
  });
});
