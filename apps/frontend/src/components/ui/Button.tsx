import type { ButtonHTMLAttributes } from "react";

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  loading?: boolean;
}

export function Button({ loading = false, disabled, className = "", children, ...props }: ButtonProps) {
  return (
    <button
      {...props}
      disabled={disabled || loading}
      aria-busy={loading || undefined}
      className={
        "inline-flex w-full items-center justify-center rounded-lg bg-brand-700 px-4 py-2.5 " +
        "text-sm font-semibold text-white transition-colors hover:bg-brand-800 " +
        "focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 " +
        "focus-visible:outline-brand-700 disabled:cursor-not-allowed disabled:opacity-60 " +
        className
      }
    >
      {children}
    </button>
  );
}
