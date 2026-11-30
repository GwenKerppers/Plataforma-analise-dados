import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { Link } from "react-router-dom";

import { Alert } from "../../components/ui/Alert";
import { Button } from "../../components/ui/Button";
import { TextField } from "../../components/ui/TextField";
import { describeError, type DescribedError } from "../../errors/describeError";
import { AuthLayout } from "../../layouts/AuthLayout";
import { authApi } from "./api";
import { forgotPasswordSchema, type ForgotPasswordValues } from "./schemas";

export function ForgotPasswordPage() {
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<ForgotPasswordValues>({ resolver: zodResolver(forgotPasswordSchema) });
  const [formError, setFormError] = useState<DescribedError | null>(null);
  const [sent, setSent] = useState(false);

  const onSubmit = handleSubmit(async (values) => {
    setFormError(null);
    try {
      await authApi.requestPasswordReset({ email: values.email });
      setSent(true);
    } catch (error) {
      setFormError(describeError(error));
    }
  });

  if (sent) {
    return (
      <AuthLayout
        title="Verifique seu e-mail"
        footer={
          <Link to="/login" className="font-medium text-brand-700 underline">
            Voltar para entrar
          </Link>
        }
      >
        {/* A mesma mensagem aparece exista a conta ou não (evita revelar quem está cadastrado). */}
        <p className="text-sm text-slate-700" role="status">
          Se o e-mail informado estiver cadastrado, enviamos um link para redefinir a senha. O
          link tem validade limitada e só pode ser usado uma vez.
        </p>
      </AuthLayout>
    );
  }

  return (
    <AuthLayout
      title="Esqueci minha senha"
      subtitle="Informe seu e-mail e enviaremos um link para criar uma nova senha."
      footer={
        <Link to="/login" className="font-medium text-brand-700 underline">
          Voltar para entrar
        </Link>
      }
    >
      <form onSubmit={onSubmit} noValidate className="space-y-5">
        {formError && <Alert supportCode={formError.supportCode}>{formError.message}</Alert>}
        <TextField
          label="E-mail"
          type="email"
          autoComplete="email"
          error={errors.email?.message}
          {...register("email")}
        />
        <Button type="submit" loading={isSubmitting}>
          {isSubmitting ? "Enviando…" : "Enviar link"}
        </Button>
      </form>
    </AuthLayout>
  );
}
