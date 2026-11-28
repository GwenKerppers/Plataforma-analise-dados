import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { Link, Navigate, useNavigate } from "react-router-dom";

import { ApiError } from "../../api/errors";
import { Alert } from "../../components/ui/Alert";
import { Button } from "../../components/ui/Button";
import { TextField } from "../../components/ui/TextField";
import {
  describeError,
  fieldNameOf,
  translateFieldError,
  type DescribedError,
} from "../../errors/describeError";
import { AuthLayout } from "../../layouts/AuthLayout";
import { useAuth } from "./AuthContext";
import { registerSchema, type RegisterValues } from "./schemas";

const SERVER_FIELDS = ["full_name", "email", "password"] as const;
type ServerField = (typeof SERVER_FIELDS)[number];

function isServerField(name: string): name is ServerField {
  return (SERVER_FIELDS as readonly string[]).includes(name);
}

export function RegisterPage() {
  const { status, register: registerUser } = useAuth();
  const navigate = useNavigate();

  const {
    register,
    handleSubmit,
    setError,
    formState: { errors, isSubmitting },
  } = useForm<RegisterValues>({ resolver: zodResolver(registerSchema) });
  const [formError, setFormError] = useState<DescribedError | null>(null);

  if (status === "loading") return <p role="status">Carregando…</p>;
  if (status === "authenticated") return <Navigate to="/" replace />;

  const onSubmit = handleSubmit(async (values) => {
    setFormError(null);
    try {
      await registerUser({
        email: values.email,
        password: values.password,
        full_name: values.full_name,
      });
      navigate("/", { replace: true });
    } catch (error) {
      if (error instanceof ApiError && error.code === "conflict") {
        setError("email", { type: "server", message: "Este e-mail já está cadastrado." });
        return;
      }
      if (error instanceof ApiError && error.code === "validation_error") {
        let mapped = false;
        for (const fieldError of error.fieldErrors) {
          const field = fieldNameOf(fieldError);
          if (isServerField(field)) {
            setError(field, { type: "server", message: translateFieldError(fieldError) });
            mapped = true;
          }
        }
        if (mapped) return;
      }
      setFormError(describeError(error));
    }
  });

  return (
    <AuthLayout
      title="Criar conta"
      subtitle="Importe seus dados e comece a analisá-los."
      footer={
        <>
          Já tem conta?{" "}
          <Link to="/login" className="font-medium text-brand-700 underline">
            Entrar
          </Link>
        </>
      }
    >
      <form onSubmit={onSubmit} noValidate className="space-y-5">
        {formError && <Alert supportCode={formError.supportCode}>{formError.message}</Alert>}
        <TextField
          label="Nome"
          autoComplete="name"
          error={errors.full_name?.message}
          {...register("full_name")}
        />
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
          autoComplete="new-password"
          hint="Use pelo menos 12 caracteres. Uma frase longa funciona bem."
          error={errors.password?.message}
          {...register("password")}
        />
        <TextField
          label="Confirmar senha"
          type="password"
          autoComplete="new-password"
          error={errors.confirmPassword?.message}
          {...register("confirmPassword")}
        />
        <Button type="submit" loading={isSubmitting}>
          {isSubmitting ? "Criando conta…" : "Criar conta"}
        </Button>
      </form>
    </AuthLayout>
  );
}
