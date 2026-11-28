import { Outlet } from "react-router-dom";

import { useAuth } from "../features/auth/AuthContext";

export function AppLayout() {
  const { user, logout } = useAuth();
  return (
    <>
      <header>
        <strong>Plataforma de Análise de Dados</strong>
        <span> {user?.email} </span>
        <button type="button" onClick={() => void logout()}>
          Sair
        </button>
      </header>
      <main>
        <Outlet />
      </main>
    </>
  );
}
