import { describe, expect, it } from "vitest";

import { forgotPasswordSchema, loginSchema, registerSchema, resetPasswordSchema } from "./schemas";

const validRegister = {
  full_name: "Ana Souza",
  email: "ana@exemplo.com",
  password: "senha-bem-longa-123",
  confirmPassword: "senha-bem-longa-123",
};

function messages(result: { success: boolean; error?: { issues: { message: string }[] } }) {
  return result.error?.issues.map((issue) => issue.message) ?? [];
}

describe("loginSchema", () => {
  it("aceita e-mail e senha e remove espaços do e-mail", () => {
    const result = loginSchema.safeParse({ email: "  ana@exemplo.com ", password: "x" });
    expect(result.success).toBe(true);
    expect(result.data?.email).toBe("ana@exemplo.com");
  });

  it("rejeita e-mail inválido e senha vazia", () => {
    const result = loginSchema.safeParse({ email: "nao-e-email", password: "" });
    expect(messages(result)).toEqual(["Informe um e-mail válido.", "Informe a senha."]);
  });
});

describe("registerSchema", () => {
  it("aceita dados válidos", () => {
    expect(registerSchema.safeParse(validRegister).success).toBe(true);
  });

  it("exige senha de pelo menos 12 caracteres", () => {
    const result = registerSchema.safeParse({
      ...validRegister,
      password: "curta",
      confirmPassword: "curta",
    });
    expect(messages(result)).toContain("A senha deve ter pelo menos 12 caracteres.");
  });

  it("rejeita senha com mais de 128 caracteres", () => {
    const long = "a".repeat(129);
    const result = registerSchema.safeParse({ ...validRegister, password: long, confirmPassword: long });
    expect(messages(result)).toContain("A senha deve ter no máximo 128 caracteres.");
  });

  it("exige confirmação igual à senha", () => {
    const result = registerSchema.safeParse({ ...validRegister, confirmPassword: "outra-senha-longa" });
    expect(messages(result)).toEqual(["As senhas não coincidem."]);
  });

  it("exige nome", () => {
    const result = registerSchema.safeParse({ ...validRegister, full_name: "   " });
    expect(messages(result)).toContain("Informe seu nome.");
  });
});

describe("forgotPasswordSchema", () => {
  it("exige e-mail válido", () => {
    expect(forgotPasswordSchema.safeParse({ email: "ana@exemplo.com" }).success).toBe(true);
    expect(messages(forgotPasswordSchema.safeParse({ email: "x" }))).toEqual([
      "Informe um e-mail válido.",
    ]);
  });
});

describe("resetPasswordSchema", () => {
  it("aceita senhas iguais com 12+ caracteres", () => {
    const password = "nova-senha-bem-longa-456";
    expect(resetPasswordSchema.safeParse({ password, confirmPassword: password }).success).toBe(true);
  });

  it("rejeita senha curta e confirmação diferente", () => {
    expect(
      messages(resetPasswordSchema.safeParse({ password: "curta", confirmPassword: "curta" })),
    ).toContain("A senha deve ter pelo menos 12 caracteres.");
    expect(
      messages(
        resetPasswordSchema.safeParse({
          password: "nova-senha-bem-longa-456",
          confirmPassword: "outra-senha-bem-longa-789",
        }),
      ),
    ).toEqual(["As senhas não coincidem."]);
  });
});
