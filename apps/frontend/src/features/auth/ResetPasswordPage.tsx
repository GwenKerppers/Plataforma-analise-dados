import { zodResolver } from "@hookform/resolvers/zod";
import { useEffect, useState } from "react";
import { useForm } from "react-hook-form";
import { Link, useLocation, useNavigate } from "react-router-dom";

import { ApiError } from "../../api/errors";
import { Alert } from "../../components/ui/Alert";
import { Button } from "../../components/ui/Button";
import { TextField } from "../../components/ui/TextField";
import { describeError, type DescribedError } from "../../errors/describeError";
import { AuthLayout } from "../../layouts/AuthLayout";
import { authApi } from "./api";
import { resetPasswordSchema, type ResetPasswordValues } from "./schemas";

type Phase = "form" | "done" | "invalid";

function tokenFromHash(hash: string): string | null {
  const value = new URLSearchParams(hash.replace(/^#/, "")).get("token");
  return value ? value : null;
}

export function ResetPasswordPage() {
  const location = useLocation();
  const navigate = useNavigate();

  // O token chega no fragmento (#token=...). Lemos uma vez e o removemos da barra de endereço,
  // para não ficar no histórico nem ser copiado por engano.
  const [token] = useState(() => tokenFromHash(location.hash));
  useEffect(() => {
    if (location.hash) {
      navigate(
        { pathname: location.pathname, search: location.search, hash: "" },
        { replace: true },
      );
    }
  }, [location.hash, location.pathname, location.search, navigate]);

  const [phase, setPhase] = useState<Phase>(token ? "form" : "invalid");
  const [formError, setFormError] = useState<DescribedError | null>(null);
  const {
    register,
    handleSubmit,
    setError,
    formState: { errors, isSubmitting },
  } = useForm<ResetPasswordValues>({ resolver: zodResolver(resetPasswordSchema) });

  const onSubmit = handleSubmit(async (values) => {
    if (!token) return;
    setFormError(null);
    try {
      await authApi.confirmPasswordReset({ token, new_password: values.password });
      setPhase("done");
    } catch (error) {
      if (error instanceof ApiError && error.code === "invalid_reset_token") {
        setPhase("invalid");
        return;
      }
      if (error instanceof ApiError && error.code === "validation_error") {
        setError("password", { type: "server", message: "A senha não atende aos requisitos." });
        return;
      }
      setFormError(describeError(error));
    }
  });

  if (phase === "done") {
    return (
      <AuthLayout title="Senha redefinida">
        <p className="text-sm text-slate-700" role="status">
          Sua senha foi alterada e todas as sessões abertas foram encerradas. Entre com a nova
          senha.
        </p>
        <p className="mt-5">
          <Link to="/login" className="font-medium text-brand-700 underline">
            Ir para entrar
          </Link>
        </p>
      </AuthLayout>
    );
  }

  if (phase === "invalid") {
    return (
      <AuthLayout title="Link inválido ou expirado">
        <p className="text-sm text-slate-700">
          Este link de redefinição não é mais válido. Cada link vale por tempo limitado e só pode ser
          usado uma vez.
        </p>
        <p className="mt-5">
          <Link to="/forgot-password" className="font-medium text-brand-700 underline">
            Solicitar um novo link
          </Link>
        </p>
      </AuthLayout>
    );
  }

  return (
    <AuthLayout title="Redefinir senha" subtitle="Escolha uma nova senha para a sua conta.">
      <form onSubmit={onSubmit} noValidate className="space-y-5">
        {formError && <Alert supportCode={formError.supportCode}>{formError.message}</Alert>}
        <TextField
          label="Nova senha"
          type="password"
          autoComplete="new-password"
          hint="Use pelo menos 12 caracteres."
          error={errors.password?.message}
          {...register("password")}
        />
        <TextField
          label="Confirmar nova senha"
          type="password"
          autoComplete="new-password"
          error={errors.confirmPassword?.message}
          {...register("confirmPassword")}
        />
        <Button type="submit" loading={isSubmitting}>
          {isSubmitting ? "Salvando…" : "Redefinir senha"}
        </Button>
      </form>
    </AuthLayout>
  );
}
