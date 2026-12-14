import { Link, NavLink, Outlet } from "react-router";
import { AccountMenu } from "../components/AccountMenu";
import { ApiStatusBadge } from "../components/ApiStatusBadge";
import { useAuth } from "../hooks/useAuth";
import { cn } from "../utilities/cn";

export function AppLayout() {
  const { user } = useAuth();
  const links = [
    { to: "/", label: "Status", show: true },
    { to: "/detect", label: "Deteksi", show: true },
    { to: "/history", label: "Riwayat", show: !!user },
    { to: "/admin/models", label: "Model", show: user?.role === "admin" },
  ];

  return (
    <div className="min-h-screen">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-4xl flex-wrap items-center justify-between gap-3 px-4 py-3">
          <div className="flex items-center gap-3">
            <Link to="/" className="text-lg font-semibold">
              PhaseGuard
            </Link>
            <ApiStatusBadge />
          </div>
          <AccountMenu />
        </div>
        <nav aria-label="Utama" className="mx-auto flex max-w-4xl gap-4 overflow-x-auto px-4">
          {links
            .filter((link) => link.show)
            .map((link) => (
              <NavLink
                key={link.to}
                to={link.to}
                end
                className={({ isActive }) =>
                  cn(
                    "border-b-2 py-2 text-sm",
                    isActive
                      ? "border-slate-900 font-medium"
                      : "border-transparent text-slate-600",
                  )
                }
              >
                {link.label}
              </NavLink>
            ))}
        </nav>
      </header>
      <main className="mx-auto max-w-4xl px-4 py-8">
        <Outlet />
      </main>
    </div>
  );
}
