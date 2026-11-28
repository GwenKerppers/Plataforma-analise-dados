import { apiFetch } from "../../api/client";
import type { LoginIn, RegisterIn, TokenOut, UserOut } from "../../api/types";

export const authApi = {
  register: (body: RegisterIn) =>
    apiFetch<UserOut>("/auth/register", { method: "POST", body: JSON.stringify(body) }),
  login: (body: LoginIn) =>
    apiFetch<TokenOut>("/auth/login", { method: "POST", body: JSON.stringify(body) }),
  logout: () => apiFetch<void>("/auth/logout", { method: "POST" }),
  me: () => apiFetch<UserOut>("/users/me"),
};
