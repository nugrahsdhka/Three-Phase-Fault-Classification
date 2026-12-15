import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, describe, expect, it, vi } from "vitest";
import { App } from "../App";
import { FaultSchematic } from "../components/prediction/FaultSchematic";
import { ApiStatusProvider } from "../contexts/ApiStatusProvider";
import { AuthProvider } from "../contexts/AuthProvider";
import { setCsrfToken } from "../services/apiClient";
import type { BatchResult, BatchValidation, Fault, User } from "../types/api";
import { toCsv } from "../utilities/csv";
import { batchCsv } from "../utilities/exportResults";

// Respons buatan khusus test; bukan keluaran model.
const fault: Fault = {
  label: "LL (A-C)",
  code: "0101",
  bits: { G: 0, C: 1, B: 0, A: 1 },
  ground_involved: false,
  phases: ["A", "C"],
};

const check: BatchValidation = {
  delimiter: ",",
  columns: ["Ia", "Ib", "Ic", "Va", "Vb", "Vc"],
  ignored_columns: ["G"],
  total_rows: 2,
  valid_rows: 1,
  invalid_rows: 1,
  preview: [
    { row: 2, values: { ia: "1", ib: "2", ic: "3", va: "4", vb: "5", vc: "6" }, error: null },
    { row: 3, values: { ia: "x", ib: "2", ic: "3", va: "4", vb: "5", vc: "6" }, error: "Ia bukan angka" },
  ],
  errors: [{ row: 3, error: "Ia bukan angka" }],
};

const result: BatchResult = {
  filename: "uji.csv",
  ignored_columns: ["G"],
  summary: {
    total_rows: 2,
    succeeded_rows: 1,
    failed_rows: 1,
    in_distribution: 1,
    out_of_distribution: 0,
    rows_with_warnings: 0,
    distribution: [{ label: "LL (A-C)", count: 1 }],
  },
  rows: [
    {
      row: 2,
      input: { ia: 1, ib: 2, ic: 3, va: 4, vb: 5, vc: 6 },
      prediction: fault,
      input_status: "in_distribution",
      nearest_distance: 0.01,
      warnings: [],
      explanation: ["Penjelasan baris uji."],
      error: null,
    },
    {
      row: 3,
      input: null,
      prediction: null,
      input_status: null,
      nearest_distance: null,
      warnings: [],
      explanation: [],
      error: "Ia bukan angka",
    },
  ],
  model: { name: "knn-test", feature_set: "raw", metric: "euclidean" },
  saved: false,
  id: null,
};

const failure = (status: number, code: string, message: string) =>
  Response.json({ error: { code, message, details: [], request_id: "t" } }, { status });

function mockServer(user: User | null, options: { invalid?: boolean; expired?: boolean } = {}) {
  const posts: { path: string; csrf: string | null; type: string | null }[] = [];
  vi.stubGlobal("fetch", async (url: string, init: RequestInit = {}) => {
    const path = url.replace("/api/v1", "");
    if (path === "/auth/me") {
      return user
        ? Response.json({ user, csrf_token: "token-csrf" })
        : failure(401, "not_authenticated", "x");
    }
    if (init.method === "POST") {
      const headers = new Headers(init.headers);
      posts.push({ path, csrf: headers.get("X-CSRF-Token"), type: headers.get("Content-Type") });
      if (options.expired) return failure(401, "not_authenticated", "Sesi sudah berakhir.");
      if (options.invalid) return failure(422, "missing_columns", "Kolom wajib tidak ada: Vc.");
      return Response.json(path.endsWith("/validate") ? check : result);
    }
    return Response.json({ status: "ok", database: "ok", version: "t" });
  });
  return posts;
}

async function openBatch() {
  render(
    <MemoryRouter initialEntries={["/detect"]}>
      <ApiStatusProvider>
        <AuthProvider>
          <App />
        </AuthProvider>
      </ApiStatusProvider>
    </MemoryRouter>,
  );
  await screen.findByText(/Hasil (tidak|otomatis) ?disimpan/);
  fireEvent.click(screen.getByRole("tab", { name: "Batch CSV" }));
}

const upload = () =>
  fireEvent.change(screen.getByLabelText("File CSV"), {
    target: { files: [new File(["Ia"], "uji.csv", { type: "text/csv" })] },
  });

afterEach(() => {
  cleanup();
  setCsrfToken(null);
  vi.unstubAllGlobals();
});

describe("batch", () => {
  it("memeriksa file, menampilkan pratinjau, lalu memproses", async () => {
    const posts = mockServer(null);
    await openBatch();
    upload();
    expect((await screen.findByRole("list", { name: "Baris bermasalah" })).textContent).toBe(
      "Baris 3: Ia bukan angka",
    );
    expect(posts).toEqual([{ path: "/predictions/batch/validate", csrf: null, type: "text/csv" }]);

    fireEvent.click(screen.getByRole("button", { name: "Proses 1 baris valid" }));
    expect(await screen.findByText("Tidak disimpan")).toBeTruthy();
    expect(posts[1].path).toBe("/predictions/batch?filename=uji.csv");
    expect(screen.getByRole("list", { name: "Distribusi kelas" }).textContent).toBe("LL (A-C)1");

    fireEvent.click(screen.getByRole("button", { name: "Detail baris 2" }));
    expect(screen.getByText("Penjelasan baris uji.")).toBeTruthy();
    const table = screen.getByRole("table", { name: "Hasil per baris" });
    expect(within(table).getByText("Ia bukan angka")).toBeTruthy();
  });

  it("menampilkan error struktur CSV dari server", async () => {
    mockServer(null, { invalid: true });
    await openBatch();
    upload();
    expect((await screen.findByRole("alert")).textContent).toBe("Kolom wajib tidak ada: Vc.");
    expect(screen.queryByRole("button", { name: /Proses/ })).toBeNull();
  });

  it("sesi berakhir: diberi tahu, lalu request berikutnya tanpa token lama", async () => {
    const posts = mockServer({ id: "1", email: "ani@example.com", role: "user" }, { expired: true });
    await openBatch();
    upload();
    expect((await screen.findByRole("alert")).textContent).toBe("Sesi sudah berakhir.");
    expect(await screen.findByText(/mengakses sebagai tamu/)).toBeTruthy();
    upload();
    await screen.findByRole("alert");
    expect(posts.map((p) => p.csrf)).toEqual(["token-csrf", null]);
  });
});

describe("ekspor", () => {
  it("menetralkan teks yang bisa dijalankan sebagai rumus, angka negatif tetap", () => {
    expect(toCsv(["a", "b", "c"], [["=1+1", -5, 'x,"y"']])).toBe(
      'a,b,c\r\n\'=1+1,-5,"x,""y"""\r\n',
    );
  });

  it("berisi satu baris per baris input, termasuk yang gagal", () => {
    const lines = batchCsv(result).trim().split("\r\n");
    expect(lines).toHaveLength(3);
    expect(lines[1]).toBe("2,1,2,3,4,5,6,LL (A-C),0,1,0,1,in_distribution,0.01,,,knn-test");
    expect(lines[2]).toBe("3,,,,,,,,,,,,,,,Ia bukan angka,knn-test");
  });
});

describe("skema gangguan", () => {
  it("hanya menandai fasa yang ada di label", () => {
    const { container } = render(<FaultSchematic fault={fault} />);
    const involved = [...container.querySelectorAll("[data-phase]")].map((g) =>
      g.getAttribute("data-involved"),
    );
    expect(involved).toEqual(["true", "false", "true"]);
    expect(screen.getByRole("img").getAttribute("aria-label")).toBe("Skema label: fasa A, C terhubung.");
  });

  it("tanpa gangguan tidak menggambar hubungan", () => {
    const none = { ...fault, label: "No Fault", phases: [], bits: { G: 0, C: 0, B: 0, A: 0 } } as Fault;
    render(<FaultSchematic fault={none} />);
    expect(screen.queryByTestId("fault-link")).toBeNull();
  });
});
