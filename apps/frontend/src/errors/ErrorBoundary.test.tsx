import { render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { ErrorBoundary } from "./ErrorBoundary";

function Bomb(): never {
  throw new Error("detalhe-tecnico-secreto");
}

afterEach(() => vi.restoreAllMocks());

describe("ErrorBoundary", () => {
  it("mostra um aviso acessível sem expor detalhes técnicos", () => {
    vi.spyOn(console, "error").mockImplementation(() => {});

    render(
      <ErrorBoundary>
        <Bomb />
      </ErrorBoundary>,
    );

    expect(screen.getByRole("alert")).toBeInTheDocument();
    expect(screen.getByText("Algo deu errado")).toBeInTheDocument();
    expect(screen.queryByText(/detalhe-tecnico-secreto/)).not.toBeInTheDocument();
  });

  it("renderiza os filhos quando não há erro", () => {
    render(
      <ErrorBoundary>
        <p>tudo certo</p>
      </ErrorBoundary>,
    );
    expect(screen.getByText("tudo certo")).toBeInTheDocument();
  });
});
