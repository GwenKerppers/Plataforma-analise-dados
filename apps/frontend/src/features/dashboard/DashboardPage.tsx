import { useAuth } from "../auth/AuthContext";

export function DashboardPage() {
  const { user } = useAuth();
  return (
    <section>
      <h1>Painel</h1>
      <p>Olá, {user?.full_name}.</p>
    </section>
  );
}
