/** Erro de API no formato Problem Details (RFC 9457) devolvido pelo backend. */

export interface FieldError {
  loc: (string | number)[];
  msg: string;
  type: string;
}

interface ApiErrorInit {
  status: number;
  code: string;
  message: string;
  requestId?: string | null;
  fieldErrors?: FieldError[];
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly requestId: string | null;
  readonly fieldErrors: FieldError[];

  constructor(init: ApiErrorInit) {
    super(init.message);
    this.name = "ApiError";
    this.status = init.status;
    this.code = init.code;
    this.requestId = init.requestId ?? null;
    this.fieldErrors = init.fieldErrors ?? [];
  }

  static async fromResponse(response: Response): Promise<ApiError> {
    let body: unknown = null;
    try {
      body = await response.json();
    } catch {
      // resposta sem JSON (ex.: erro de proxy): cai na mensagem genérica
    }
    const problem = isRecord(body) ? body : {};
    return new ApiError({
      status: response.status,
      code: typeof problem.code === "string" ? problem.code : `http_${response.status}`,
      message: typeof problem.detail === "string" ? problem.detail : "Ocorreu um erro inesperado.",
      requestId: typeof problem.request_id === "string" ? problem.request_id : null,
      fieldErrors: Array.isArray(problem.errors) ? (problem.errors as FieldError[]) : [],
    });
  }

  static network(): ApiError {
    return new ApiError({
      status: 0,
      code: "network_error",
      message: "Não foi possível conectar ao servidor. Verifique sua conexão.",
    });
  }
}
