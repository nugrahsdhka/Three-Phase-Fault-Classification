import { cleanup, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, describe, expect, it, vi } from "vitest";
import { App } from "../App";
import { ApiStatusProvider } from "../contexts/ApiStatusProvider";
import { AuthProvider } from "../contexts/AuthProvider";

const errorResponse = (status: number, code: string) =>
  Response.json({ error: { code, message: code, details: [], request_id: "t" } }, { status });

// fetch di-mock hanya di dalam test; aplikasi selalu memanggil API sungguhan.
function mockApi(ready: boolean) {
  vi.stubGlobal("fetch", async (url: string) => {
    if (url.endsWith("/auth/me")) return errorResponse(401, "not_authenticated");
    if (url.endsWith("/health")) {
      return Response.json({ status: "ok", version: "0.1.0" });
    }
    const state = ready ? "ok" : "unavailable";
    return Response.json({ status: state, database: state }, { status: ready ? 200 : 503 });
  });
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

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("status sistem", () => {
  it("menampilkan database terhubung", async () => {
    mockApi(true);
    renderAt("/");
    expect(await screen.findByText("Terhubung")).toBeTruthy();
    expect(screen.getByText("Sistem siap")).toBeTruthy();
  });

  it("memperlakukan 503 sebagai database tidak terhubung", async () => {
    mockApi(false);
    renderAt("/");
    expect(await screen.findByText("Tidak terhubung")).toBeTruthy();
    expect(screen.queryByRole("alert")).toBeNull();
  });

  it("menampilkan error saat API tidak bisa dihubungi", async () => {
    vi.stubGlobal("fetch", async () => {
      throw new TypeError("offline");
    });
    renderAt("/");
    expect((await screen.findByRole("alert")).textContent).toContain("API tidak dapat dihubungi");
  });

  it("memberi tahu bila halaman tidak ada", () => {
    mockApi(true);
    renderAt("/tidak-ada");
    expect(screen.getByText("Halaman tidak ditemukan")).toBeTruthy();
  });
});
