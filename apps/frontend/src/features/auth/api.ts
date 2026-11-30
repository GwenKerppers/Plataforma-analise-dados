import { apiFetch } from "../../api/client";
import type {
  LoginIn,
  MessageOut,
  PasswordResetConfirmIn,
  PasswordResetRequestIn,
  RegisterIn,
  TokenOut,
  UserOut,
} from "../../api/types";

export const authApi = {
  register: (body: RegisterIn) =>
    apiFetch<UserOut>("/auth/register", { method: "POST", body: JSON.stringify(body) }),
  login: (body: LoginIn) =>
    apiFetch<TokenOut>("/auth/login", { method: "POST", body: JSON.stringify(body) }),
  logout: () => apiFetch<void>("/auth/logout", { method: "POST" }),
  me: () => apiFetch<UserOut>("/users/me"),
  requestPasswordReset: (body: PasswordResetRequestIn) =>
    apiFetch<MessageOut>("/auth/password-reset/request", {
      method: "POST",
      body: JSON.stringify(body),
    }),
  confirmPasswordReset: (body: PasswordResetConfirmIn) =>
    apiFetch<void>("/auth/password-reset/confirm", {
      method: "POST",
      body: JSON.stringify(body),
    }),
};
