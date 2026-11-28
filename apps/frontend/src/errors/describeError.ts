import { ApiError, type FieldError } from "../api/errors";

export interface DescribedError {
  message: string;
  supportCode: string | null;
}

/** Texto de erro para o usuário a partir de qualquer exceção. Nunca expõe detalhes internos. */
export function describeError(error: unknown): DescribedError {
  if (!(error instanceof ApiError)) {
    return { message: "Ocorreu um erro inesperado. Tente novamente.", supportCode: null };
  }
  if (error.status === 0) {
    return { message: error.message, supportCode: null };
  }
  if (error.status === 429) {
    return { message: "Muitas tentativas. Aguarde um instante e tente novamente.", supportCode: null };
  }
  if (error.status >= 500) {
    return {
      message: "O servidor não conseguiu concluir a operação. Tente novamente em instantes.",
      supportCode: error.requestId,
    };
  }
  return { message: error.message, supportCode: error.requestId };
}

// O backend devolve mensagens de validação em inglês (Pydantic); aqui mostramos em português.
const FIELD_MESSAGES: Record<string, string> = {
  string_too_short: "Valor muito curto.",
  string_too_long: "Valor muito longo.",
  missing: "Campo obrigatório.",
  value_error: "Valor inválido.",
};

export function translateFieldError(error: FieldError): string {
  return FIELD_MESSAGES[error.type] ?? "Valor inválido.";
}

/** Último elemento do caminho do erro (ex.: ["body", "email"] -> "email"). */
export function fieldNameOf(error: FieldError): string {
  return String(error.loc[error.loc.length - 1]);
}
