import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { Link, Navigate, useLocation, useNavigate } from "react-router-dom";

import { Alert } from "../../components/ui/Alert";
import { Button } from "../../components/ui/Button";
import { TextField } from "../../components/ui/TextField";
import { describeError, type DescribedError } from "../../errors/describeError";
import { AuthLayout } from "../../layouts/AuthLayout";
import { useAuth } from "./AuthContext";
import { loginSchema, type LoginValues } from "./schemas";

interface LocationState {
  from?: { pathname?: string };
}

export function LoginPage() {
  const { status, login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const from = (location.state as LocationState | null)?.from?.pathname ?? "/";

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<LoginValues>({ resolver: zodResolver(loginSchema) });
  const [formError, setFormError] = useState<DescribedError | null>(null);

  if (status === "loading") return <p role="status">Carregando…</p>;
  if (status === "authenticated") return <Navigate to={from} replace />;

  const onSubmit = handleSubmit(async (values) => {
    setFormError(null);
    try {
      await login(values.email, values.password);
      navigate(from, { replace: true });
    } catch (error) {
      setFormError(describeError(error));
    }
  });

  return (
    <AuthLayout
      title="Entrar"
      subtitle="Acesse seus conjuntos de dados e análises."
      footer={
        <>
          Ainda não tem conta?{" "}
          <Link to="/register" className="font-medium text-brand-700 underline">
            Criar conta
          </Link>
        </>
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
        <TextField
          label="Senha"
          type="password"
          autoComplete="current-password"
          error={errors.password?.message}
          {...register("password")}
        />
        <p className="-mt-2 text-right text-sm">
          <Link to="/forgot-password" className="font-medium text-brand-700 underline">
            Esqueci minha senha
          </Link>
        </p>
        <Button type="submit" loading={isSubmitting}>
          {isSubmitting ? "Entrando…" : "Entrar"}
        </Button>
      </form>
    </AuthLayout>
  );
}
