import { describe, expect, it } from "vitest";

import { loginSchema, registerSchema } from "./schemas";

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
