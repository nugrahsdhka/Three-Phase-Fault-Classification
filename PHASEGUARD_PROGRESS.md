# PhaseGuard — Progress

Terakhir diperbarui: 14 Desember 2026 · Basis: commit `53062ec`

## Tahap selesai

- [x] **Tahap 0 — Audit dan perencanaan**
  - [x] Inspeksi seluruh file repository
  - [x] Audit pipeline ML, dataset, dan label
  - [x] Reproduksi `main.py`, `compare_features.py`, `check_generalization.py`, `clasify.py` pada salinan kerja
  - [x] Arsitektur, database, API, pemetaan fitur
  - [x] Kedua dokumen dibuat
- [x] **Tahap 1 — Fondasi** (selesai)
  - [x] Backend: FastAPI, settings dari environment, `/api/v1`, CORS, error terpusat, validasi, logging, health
  - [x] Database: engine, session, Base, Alembic, migrasi baseline `0001` (tanpa tabel)
  - [x] Frontend: React, TypeScript, Vite, Tailwind, React Router, API client, komponen, halaman status
  - [x] Docker: Dockerfile, Compose (`db`, `migrate`, `backend`, `frontend`), healthcheck, volume
  - [x] Docker Compose dijalankan di komputer pengguna (localhost:8081): Sistem siap, API berjalan, database terhubung (screenshot, 14 Des 2026)

## Belum dikerjakan

- [ ] Tahap 2 — Authentication dan layout
- [ ] Tahap 3 — Inti ML, worker, registry
- [ ] Tahap 4 — Fault Detection
- [ ] Tahap 5 — Prediction History + ekspor
- [ ] Tahap 6 — Model Performance + About
- [ ] Tahap 7 — Dataset Explorer
- [ ] Tahap 8 — Dashboard
- [ ] Tahap 9 — Model Management
- [ ] Tahap 10 — Settings, hardening, E2E

## Perubahan Tahap 1

| Path | Isi |
|---|---|
| `backend/app/` | `api`, `core`, `database`, `models`, `schemas`, `services`; `ml` dan `authentication` masih kosong |
| `backend/alembic/`, `alembic.ini` | Migrasi; URL dibaca dari environment |
| `backend/tests/` | 13 test |
| `backend/requirements*.lock` | Versi dipatok dengan hash |
| `frontend/src/` | `pages`, `components`, `layouts`, `hooks`, `services`, `types`, `contexts`, `utilities` |
| `docker-compose.yml`, `.env.example`, `*/Dockerfile`, `*/.dockerignore`, `frontend/nginx.conf` | Infrastruktur |
| `.gitignore` | **Satu-satunya file lama yang diubah**: hanya menambah baris (`.env`, `node_modules/`, dll.) |

Endpoint yang ada: `GET /api/v1/health` (proses hidup) dan `GET /api/v1/health/ready` (database; 503 bila tidak terjangkau). `/api/docs` hanya aktif bila `APP_ENV` bukan `production`.

Format error: `{"error": {"code", "message", "details", "request_id"}}`.

## Hasil pengujian (14 Des 2026)

| Pemeriksaan | Hasil |
|---|---|
| `ruff check` / `ruff format --check` | Lulus |
| `pytest` (termasuk database sungguhan, PostgreSQL 16) | 13 lulus, 1 peringatan deprecation dari Starlette TestClient (`httpx`) |
| Startup backend + health | 200; readiness 200 → 503 (DB mati) → 200 |
| `alembic upgrade` / `downgrade base` / `upgrade` / `check` | Lulus |
| Frontend `typecheck`, `test` (4), `build`, `npm audit` | Lulus, 0 kerentanan |
| Vite dev server + proxy `/api` | Lulus |
| `docker compose config` | Valid; gagal dengan pesan jelas bila password kosong |
| `docker compose build` dengan image resmi | **Gagal di lingkungan pengembangan**: Docker Hub diblokir kebijakan jaringan (HTTP 403) |
| Compose build + up dengan **image pengganti lokal** | Lulus (rincian di bawah) |
| Screenshot UI (1000 px dan 375 px) | Tanpa overflow; tidak ada error console selain 503 yang disengaja |

### Uji Compose dengan image pengganti

Image dasar dirakit dari sistem lokal dan diberi nama sama dengan image resmi. Dockerfile dan `docker-compose.yml` dipakai tanpa perubahan; hanya file override sementara (`build.network: host`).

Terbukti: urutan `db` → `migrate` → `backend` → `frontend`, healthcheck, proxy Nginx, fallback SPA, header keamanan, `frontend` tidak bisa menjangkau `db`, backend (uid 10001) dan frontend (uid 101) berjalan non-root, data bertahan setelah `down`/`up`, backend dibuat ulang tetap terjangkau, password tidak muncul di log backend.

**Tidak terbukti:** perilaku image resmi `postgres:17-alpine`, `python:3.13-slim`, `node:22-alpine`, `nginxinc/nginx-unprivileged:1.29-alpine` (pengganti memakai PostgreSQL 16, Nginx 1.24, dan userland Ubuntu).

Verifikasi lanjutan di komputer pengguna (14 Des 2026): aplikasi berjalan di `localhost:8081` dengan API dan database sehat. Ini menutup kegagalan build image resmi pada tabel di atas, yang hanya terjadi di lingkungan pengembangan.

## Cara menjalankan

```bash
cp .env.example .env        # isi POSTGRES_PASSWORD, mis. dari: openssl rand -hex 32
docker compose up --build -d --wait
# buka http://localhost:8080
docker compose down         # tambahkan -v HANYA bila ingin menghapus data database
```

Pengembangan lokal (butuh PostgreSQL sendiri di localhost:5432):

```bash
cd backend
python -m venv .venv && . .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements-dev.lock
export POSTGRES_DB=phaseguard POSTGRES_USER=phaseguard POSTGRES_PASSWORD=... APP_ENV=development
alembic upgrade head
uvicorn app.main:create_app --factory --reload
pytest                       # RUN_DB_TESTS=1 untuk menyertakan test database

cd ../frontend               # terminal kedua
npm ci && npm run dev        # http://localhost:5173
```

## Temuan penting

1. Model: KNN scikit-learn di dalam `Pipeline` dengan `StandardScaler`.
2. Tidak ada model tersimpan maupun notebook di repository.
3. Urutan label **G C B A**; urutan fitur Ia, Ib, Ic, Va, Vb, Vc.
4. Hanya 6 dari 12 kelas ada di data asli; sisanya hasil rotasi fasa.
5. Run reproduksi: k=1, euclidean, uniform; test augmented akurasi 0,9292, F1 macro 0,9230; baris asli saja akurasi 0,8792.
6. LLL (F1 0,56) dan LLLG (F1 0,62) sering tertukar.
7. Hasil evaluasi peka terhadap cara split (data berurutan).
8. Skor 0% dari `check_generalization.py` terjadi secara konstruksi.
9. README menyebut `predict.py`, padahal file bernama `clasify.py`.
10. `clasify.py` crash pada input `nan`.

Rincian: bagian 2 di `PHASEGUARD_IMPLEMENTATION_PLAN.md`.

## Keputusan teknis

| # | Keputusan | Alasan |
|---|---|---|
| K1 | `Data/`, `model/`, `clasify.py` tidak dipindah atau diubah; aplikasi di `backend/` dan `frontend/` | Kompatibilitas |
| K2 | Web memakai fungsi ML asli lewat satu adapter | Hindari dua implementasi |
| K3 | Default tetap `raw` + augmentasi | Hasil terbaik pada run reproduksi |
| K4 | Training di worker; antrean di PostgreSQL | API tidak terblokir, tanpa layanan tambahan |
| K5 | Tidak ada upload file model | `joblib` bisa menjalankan kode |
| K6 | Sesi server-side, Argon2id, CSRF, tanpa registrasi publik | Keamanan |
| K7 | Dataset tetap CSV read-only | Jangan ubah data asli |
| K8 | Metrik selalu dari artefak model, tidak di-hardcode | Tanpa dummy metrics |
| K9 | Struktur backend mengikuti permintaan: `database/`, `models/`, `authentication/` (bukan `db/`) | Permintaan Tahap 1 |
| K10 | SQLAlchemy sinkron + psycopg 3 | Sederhana; FastAPI menjalankan route sinkron di threadpool |
| K11 | Migrasi baseline kosong; tabel dibuat di Tahap 2 | Desain `users`/`sessions` difinalkan saat authentication |
| K12 | `migrate` sebagai service sekali jalan | Skema siap sebelum API start |
| K13 | Port database dan backend tidak dipublikasikan | Akses hanya lewat Nginx |
| K14 | TypeScript 6.0 (bukan 7) | Pilihan konservatif untuk kompatibilitas tooling |
| K15 | Antarmuka berbahasa Indonesia | Asumsi, pertanyaan 2 belum dijawab |

## Catatan untuk tahap berikutnya

- Tahap 3 butuh `model/` dan `Data/` di container: ubah build context backend ke root atau mount read-only, dan tambahkan service `worker`.
- Rate limit login (Tahap 2) butuh IP asli: aktifkan `--proxy-headers` Uvicorn hanya untuk Nginx.
- TanStack Query dan Recharts belum dipasang; ditambahkan saat benar-benar dipakai.
- HTTPS belum dikonfigurasi (menunggu keputusan deployment).

## Pertanyaan terbuka

1. Siapa penggunanya: hanya Anda, atau banyak akun dengan role? (asumsi: admin + user)
2. Bahasa antarmuka: Indonesia atau Inggris?
3. Deployment: lokal saja atau server publik (perlu HTTPS dan domain)?
4. Boleh memperbaiki README/nama `clasify.py` dan menghapus `__pycache__`?
5. Apa satuan arus/tegangan dan sumber dataset?

## Risiko dan keterbatasan

| Risiko | Mitigasi |
|---|---|
| Metrik dianggap performa lapangan | Tampilkan keterbatasan di Performance dan About |
| Kelas sintetis tidak tervalidasi | Tandai di UI |
| LLL/LLLG tertukar | Peringatan pada hasil |
| k=1 sensitif terhadap noise; suara 100% menyesatkan | Jangan sebut "confidence"; tampilkan jarak tetangga |
| Model joblib tidak portabel antar versi scikit-learn | Pin versi; latih ulang di container |
| Hasil di versi library lain bisa berbeda | Catat versi per model |
| Lisensi dan asal dataset tidak jelas | Konfirmasi sebelum publikasi |
| Sistem ini alat klasifikasi per sampel, bukan proteksi real-time | Jangan dipakai untuk keputusan proteksi/keselamatan |

## File yang tidak boleh diubah sembarangan

| File | Alasan |
|---|---|
| `Data/classData.csv` | Data asli. SHA-256 `cb9379e01f23f2e7bf5e22ae4742729cb65493923592ffbf7af66c5664265a67` |
| `model/config.py` | Urutan bit, urutan fitur, mapping kelas, seed, grid |
| `model/features.py` | Urutan dan rumus fitur; perubahan merusak model lama |
| `model/augment.py` | Logika rotasi fitur + label |
| `model/data_loader.py` | Urutan split → augmentasi (mencegah leakage) |
| `model/train_knn.py` | Definisi pipeline dan CV |
| `model/evaluate.py`, `model/main.py` | Format artefak yang akan dibaca aplikasi |
| `clasify.py` | CLI yang sudah berfungsi |