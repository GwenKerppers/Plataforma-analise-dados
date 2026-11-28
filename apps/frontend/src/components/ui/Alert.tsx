import type { ReactNode } from "react";

interface AlertProps {
  children: ReactNode;
  supportCode?: string | null;
}

/** Mensagem de erro de formulário. `role="alert"` faz leitores de tela anunciá-la. */
export function Alert({ children, supportCode }: AlertProps) {
  return (
    <div
      role="alert"
      className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-900"
    >
      <p>{children}</p>
      {supportCode && <p className="mt-1 text-xs text-red-800">Código de suporte: {supportCode}</p>}
    </div>
  );
}
