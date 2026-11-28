import { useAuth } from "../auth/AuthContext";

export function DashboardPage() {
  const { user } = useAuth();
  return (
    <section>
      <h1 className="text-2xl font-semibold tracking-tight">Painel</h1>
      <p className="mt-1.5 text-slate-600">Olá, {user?.full_name}.</p>
    </section>
  );
}
