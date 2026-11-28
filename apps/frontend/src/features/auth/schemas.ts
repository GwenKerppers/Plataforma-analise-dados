import { z } from "zod";

// Validação só para dar retorno imediato ao usuário. A fonte de verdade das regras é o backend,
// que valida tudo de novo; se as regras divergirem, vale a resposta da API.

const email = z.string().trim().email("Informe um e-mail válido.");

export const loginSchema = z.object({
  email,
  password: z.string().min(1, "Informe a senha."),
});

export const registerSchema = z
  .object({
    full_name: z
      .string()
      .trim()
      .min(1, "Informe seu nome.")
      .max(120, "O nome deve ter no máximo 120 caracteres."),
    email,
    password: z
      .string()
      .min(12, "A senha deve ter pelo menos 12 caracteres.")
      .max(128, "A senha deve ter no máximo 128 caracteres."),
    confirmPassword: z.string().min(1, "Confirme a senha."),
  })
  .refine((data) => data.password === data.confirmPassword, {
    message: "As senhas não coincidem.",
    path: ["confirmPassword"],
  });

export type LoginValues = z.infer<typeof loginSchema>;
export type RegisterValues = z.infer<typeof registerSchema>;
