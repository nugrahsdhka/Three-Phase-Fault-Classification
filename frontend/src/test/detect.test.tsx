import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, describe, expect, it, vi } from "vitest";
import { App } from "../App";
import { ApiStatusProvider } from "../contexts/ApiStatusProvider";
import { AuthProvider } from "../contexts/AuthProvider";
import { setCsrfToken } from "../services/apiClient";
import type { PredictionResult, User } from "../types/api";
import { parseMeasurement } from "../utilities/measurement";

// Respons buatan khusus test; bukan keluaran model.
const response: PredictionResult = {
  prediction: {
    label: "LG (A-G)",
    code: "1001",
    bits: { G: 1, C: 0, B: 0, A: 1 },
    ground_involved: true,
    phases: ["A"],
  },
  input: { ia: 1.5, ib: 2, ic: 3, va: 0.1, vb: 0.2, vc: 0.3 },
  input_assessment: {
    status: "out_of_distribution",
    ranges: [{ feature: "Ia", value: 1.5, min: -1, max: 1, within: false }],
    standardized_outliers: [],
    nearest_distance: 0.5,
    distance_threshold: 0.1,
    distance_exceeded: true,
  },
  voting: { k: 1, weights: "uniform", distribution: [{ label: "LG (A-G)", count: 1, share: 1 }] },
  neighbors: [
    {
      rank: 1,
      label: "LG (A-G)",
      distance: 0.5,
      used_in_vote: true,
      synthetic: true,
      values: { ia: 1, ib: 2, ic: 3, va: 0.1, vb: 0.2, vc: 0.3 },
    },
  ],
  warnings: [{ code: "out_of_range", message: "Ia di luar rentang data latih." }],
  explanation: ["Kalimat penjelasan uji."],
  model: { name: "knn-test", feature_set: "raw", metric: "euclidean" },
  saved: false,
  id: null,
};

function mockServer(user: User | null, fail = false) {
  const posts: { body: unknown; csrf: string | null }[] = [];
  vi.stubGlobal("fetch", async (url: string, init: RequestInit = {}) => {
    const path = url.replace("/api/v1", "");
    if (path === "/auth/me") {
      return user
        ? Response.json({ user, csrf_token: "token-csrf" })
        : Response.json(
            { error: { code: "not_authenticated", message: "x", details: [], request_id: "t" } },
            { status: 401 },
          );
    }
    if (path === "/predictions" && init.method === "POST") {
      posts.push({
        body: JSON.parse(init.body as string),
        csrf: new Headers(init.headers).get("X-CSRF-Token"),
      });
      return fail
        ? Response.json(
            {
              error: {
                code: "model_unavailable",
                message: "Model belum tersedia.",
                details: [],
                request_id: "t",
              },
            },
            { status: 503 },
          )
        : Response.json(response);
    }
    return Response.json({ status: "ok", database: "ok", version: "t" });
  });
  return posts;
}

async function openAndFill(values: string[]) {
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
  ["Ia", "Ib", "Ic", "Va", "Vb", "Vc"].forEach((label, i) => {
    fireEvent.change(screen.getByLabelText(label), { target: { value: values[i] } });
  });
}

const submit = () => fireEvent.click(screen.getByRole("button", { name: "Klasifikasikan" }));

afterEach(() => {
  cleanup();
  setCsrfToken(null);
  vi.unstubAllGlobals();
});

describe("parseMeasurement", () => {
  it("menerima titik, koma, tanda, dan notasi ilmiah", () => {
    expect(["1.5", " -1,5 ", "+.5", "2e-3"].map(parseMeasurement)).toEqual([1.5, -1.5, 0.5, 0.002]);
  });

  it("menolak isian yang bukan angka berhingga dalam batas", () => {
    for (const text of ["", " ", "abc", "1,2,3", "0x10", "Infinity", "NaN", "1e7"]) {
      expect(parseMeasurement(text), text).toBeNull();
    }
  });
});

describe("halaman Deteksi", () => {
  it("guest mengirim enam nilai sesuai nama fitur dan melihat hasilnya", async () => {
    const posts = mockServer(null);
    await openAndFill(["1,5", "2", "3", "0.1", "0.2", "0.3"]);
    submit();
    expect(await screen.findByText("Di luar sebaran data latih")).toBeTruthy();
    expect(posts).toEqual([
      { body: { ia: 1.5, ib: 2, ic: 3, va: 0.1, vb: 0.2, vc: 0.3 }, csrf: null },
    ]);
    expect(screen.getByText("Ia di luar rentang data latih.")).toBeTruthy();
    expect(screen.getByText("rotasi fasa (sintetis)")).toBeTruthy();
    const values = screen.getByRole("table", { name: "Nilai tetangga" });
    expect(values.textContent).toBe("#Ia11"); // header lalu peringkat 1, Ia=1
    expect(screen.getByText(/bukan probabilitas/)).toBeTruthy();
    expect(screen.getByText("Kalimat penjelasan uji.")).toBeTruthy();
    expect(screen.getByRole("img", { name: "Skema label: fasa A terhubung ke ground." })).toBeTruthy();
    expect(screen.getByRole("button", { name: "Ekspor CSV" })).toBeTruthy();

    // Mengubah isian menghapus hasil lama agar tidak tertukar.
    fireEvent.change(screen.getByLabelText("Ia"), { target: { value: "9" } });
    expect(screen.queryByText("Di luar sebaran data latih")).toBeNull();
  });

  it("pengguna login menyertakan token CSRF", async () => {
    const posts = mockServer({ id: "1", email: "ani@example.com", role: "user" });
    await openAndFill(["1", "2", "3", "0.1", "0.2", "0.3"]);
    submit();
    await screen.findByText("Di luar sebaran data latih");
    expect(posts[0].csrf).toBe("token-csrf");
  });

  it("isian tidak sah tidak dikirim", async () => {
    const posts = mockServer(null);
    await openAndFill(["abc", "2", "", "0.1", "0.2", "0.3"]);
    submit();
    expect(screen.getByRole("alert").textContent).toContain("Ia, Ic");
    expect(posts).toEqual([]);
  });

  it("menampilkan error dari API", async () => {
    mockServer(null, true);
    await openAndFill(["1", "2", "3", "0.1", "0.2", "0.3"]);
    submit();
    expect((await screen.findByRole("alert")).textContent).toBe("Model belum tersedia.");
  });
});
