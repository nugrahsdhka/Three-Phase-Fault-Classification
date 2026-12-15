import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, describe, expect, it, vi } from "vitest";
import { App } from "../App";
import { ApiStatusProvider } from "../contexts/ApiStatusProvider";
import { AuthProvider } from "../contexts/AuthProvider";
import { setCsrfToken } from "../services/apiClient";
import type { User } from "../types/api";

const user: User = { id: "1", email: "ani@example.com", role: "user" };

const error = (status: number, code: string, message = code) =>
  Response.json({ error: { code, message, details: [], request_id: "t" } }, { status });

/** Server tiruan khusus test dengan satu sesi di memori. */
function mockServer(initial: User | null, options: { badPassword?: boolean } = {}) {
  let current = initial;
  const calls: { path: string; csrf: string | null }[] = [];
  vi.stubGlobal("fetch", async (url: string, init: RequestInit = {}) => {
    const path = url.replace("/api/v1", "");
    calls.push({ path, csrf: new Headers(init.headers).get("X-CSRF-Token") });
    const session = () => Response.json({ user: current, csrf_token: "token-csrf" });
    if (path === "/auth/me") return current ? session() : error(401, "not_authenticated");
    if (path === "/auth/login" || path === "/auth/register") {
      if (options.badPassword) return error(401, "invalid_credentials", "Email atau password salah.");
      current = user;
      return session();
    }
    if (path === "/auth/logout") {
      current = null;
      return new Response(null, { status: 204 });
    }
    if (path === "/predictions" || path === "/predictions/batches") {
      return Response.json({ items: [], total: 0 });
    }
    return Response.json({ status: "ok", database: "ok", version: "t" });
  });
  return calls;
}

const renderAt = (path: string) =>
  render(
    <MemoryRouter initialEntries={[path]}>
      <ApiStatusProvider>
        <AuthProvider>
          <App />
        </AuthProvider>
      </ApiStatusProvider>
    </MemoryRouter>,
  );

const type = (label: string, value: string) =>
  fireEvent.change(screen.getByLabelText(label), { target: { value } });

afterEach(() => {
  cleanup();
  setCsrfToken(null);
  vi.unstubAllGlobals();
});

describe("authentication", () => {
  it("guest dapat membuka Deteksi tanpa login", async () => {
    mockServer(null);
    renderAt("/detect");
    expect(await screen.findByText(/mengakses sebagai tamu/)).toBeTruthy();
    expect(screen.queryByRole("link", { name: "Riwayat" })).toBeNull();
  });

  it("halaman terlindungi mengarah ke login, lalu kembali setelah masuk", async () => {
    mockServer(null);
    renderAt("/history");
    expect(await screen.findByRole("heading", { name: "Masuk" })).toBeTruthy();
    type("Email", user.email);
    type("Password", "kata-sandi-panjang");
    fireEvent.click(screen.getByRole("button", { name: "Masuk" }));
    expect(await screen.findByText("Belum ada riwayat prediksi.")).toBeTruthy();
  });

  it("menampilkan pesan saat kredensial salah", async () => {
    mockServer(null, { badPassword: true });
    renderAt("/login");
    await screen.findByRole("heading", { name: "Masuk" });
    type("Email", user.email);
    type("Password", "salah");
    fireEvent.click(screen.getByRole("button", { name: "Masuk" }));
    expect((await screen.findByRole("alert")).textContent).toBe("Email atau password salah.");
  });

  it("register menolak konfirmasi yang berbeda tanpa memanggil API", async () => {
    const calls = mockServer(null);
    renderAt("/register");
    await screen.findByRole("heading", { name: "Daftar" });
    type("Email", user.email);
    type("Password", "kata-sandi-panjang");
    type("Ulangi password", "berbeda-sama-sekali");
    fireEvent.click(screen.getByRole("button", { name: "Buat akun" }));
    expect((await screen.findByRole("alert")).textContent).toContain("tidak sama");
    expect(calls.some((c) => c.path === "/auth/register")).toBe(false);
  });

  it("memulihkan sesi saat dimuat dan logout mengirim token CSRF", async () => {
    const calls = mockServer(user);
    renderAt("/history");
    expect(await screen.findByText(user.email)).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Keluar" }));
    await waitFor(() => expect(screen.queryByText(user.email)).toBeNull());
    expect(calls.find((c) => c.path === "/auth/logout")?.csrf).toBe("token-csrf");
    expect(await screen.findByRole("heading", { name: "Masuk" })).toBeTruthy();
  });

  it("pengguna biasa tidak melihat Model Management", async () => {
    const calls = mockServer(user);
    renderAt("/admin/models");
    expect(await screen.findByText("Anda tidak memiliki akses ke halaman ini.")).toBeTruthy();
    expect(calls.some((c) => c.path === "/models")).toBe(false);
  });
});
