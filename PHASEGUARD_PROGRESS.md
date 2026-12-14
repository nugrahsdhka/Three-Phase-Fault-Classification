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
- [x] **Tahap 2 — Database dan authentication**
  - [x] 8 tabel + migrasi `0002`
  - [x] Register, login, logout, current user, sesi, CSRF, rate limit, role
  - [x] Halaman Masuk/Daftar, AuthContext, protected route, logout
  - [x] Test backend, frontend, dan browser
  - [x] Dijalankan di komputer pengguna (localhost:8081): akun masuk, halaman Deteksi dan menu Riwayat tampil (screenshot, 14 Des 2026); akses admin belum diverifikasi di sana

## Belum dikerjakan

- [ ] Tahap 3 — Inti ML, worker, registry
- [ ] Tahap 4 — Fault Detection
- [ ] Tahap 5 — Prediction History + ekspor
- [ ] Tahap 6 — Model Performance + About
- [ ] Tahap 7 — Dataset Explorer
- [ ] Tahap 8 — Dashboard
- [ ] Tahap 9 — Model Management
- [ ] Tahap 10 — Settings, hardening, E2E

## Perubahan Tahap 2

| Path | Isi |
|---|---|
| `backend/app/models/`, `alembic/versions/*0002*` | Skema database |
| `backend/app/authentication/` | Password, sesi, dependency otorisasi, pemeriksaan Origin, rate limit |
| `backend/app/api/v1/{auth,predictions,models}.py`, `services/`, `schemas/` | Endpoint |
| `backend/app/cli.py` | `create-admin`, `set-role` |
| `frontend/src/` | `AuthProvider`, `ProtectedRoute`, `AuthForm`, halaman Deteksi/Riwayat/Model, navigasi |
| `frontend/nginx.conf` | `Host $http_host`, `X-Forwarded-For` ditimpa |
| `backend/Dockerfile` | Uvicorn `--proxy-headers` |
| `docker-compose.yml`, `.env.example` | Variabel sesi (punya nilai default; `.env` lama tetap berlaku) |

Dependency baru: `argon2-cffi`, `email-validator`. Tidak ada perubahan pada `Data/`, `model/`, `clasify.py`.

Yang **belum** berfungsi: prediksi (halaman Deteksi hanya memberi tahu bahwa model belum ada), batch, training, aktivasi.

## Hasil pengujian Tahap 2 (14 Des 2026)

| Pemeriksaan | Hasil |
|---|---|
| `pytest` dengan PostgreSQL 16 (auth, sesi, role, kepemilikan, migrasi) | 50 lulus, 1 peringatan deprecation dari TestClient |
| `ruff check` / `format --check` | Lulus |
| `alembic check`, downgrade ke `0001` dan `base`, upgrade lagi | Lulus |
| Upgrade volume database Tahap 1 ke Tahap 2 di Compose | Lulus (`0001` → `0002`) |
| Frontend `typecheck`, `test` (10), `build`, `npm audit` | Lulus, 0 kerentanan |
| Chromium lewat Nginx di `http://localhost` | Guest, register, reload, logout, password salah, admin, role, tampilan 375 px: lulus |
| Cookie di browser | `__Host-`, HttpOnly, Secure, SameSite=Lax; tidak terbaca JavaScript |
| Origin asing; rate limit dengan `X-Forwarded-For` palsu | 403; tetap 429 |
| Password di log backend | Tidak ditemukan |
| Proxy `npm run dev` | Lulus |

Uji Compose memakai image pengganti lokal (Docker Hub diblokir di lingkungan pengembangan).

## Cara menjalankan

```bash
cp .env.example .env        # isi POSTGRES_PASSWORD, mis. dari: openssl rand -hex 32
docker compose up --build -d --wait
# membuat admin (password ditanyakan):
docker compose exec backend python -m app.cli create-admin email@anda.com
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
pytest                       # test database: RUN_DB_TESTS=1 dan POSTGRES_DB berakhiran _test
                             # (database test DIKOSONGKAN setiap test)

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
| K6 | Sesi server-side, Argon2id, CSRF; registrasi publik selalu role `user` | Keamanan; registrasi diminta di Tahap 2 |
| K7 | Dataset tetap CSV read-only | Jangan ubah data asli |
| K8 | Metrik selalu dari artefak model, tidak di-hardcode | Tanpa dummy metrics |
| K9 | Struktur backend mengikuti permintaan: `database/`, `models/`, `authentication/` (bukan `db/`) | Permintaan Tahap 1 |
| K10 | SQLAlchemy sinkron + psycopg 3 | Sederhana; FastAPI menjalankan route sinkron di threadpool |
| K11 | Migrasi baseline kosong; tabel dibuat di Tahap 2 | Desain `users`/`sessions` difinalkan saat authentication |
| K12 | `migrate` sebagai service sekali jalan | Skema siap sebelum API start |
| K13 | Port database dan backend tidak dipublikasikan | Akses hanya lewat Nginx |
| K14 | TypeScript 6.0 (bukan 7) | Pilihan konservatif untuk kompatibilitas tooling |
| K15 | Antarmuka berbahasa Indonesia | Asumsi, pertanyaan 2 belum dijawab |
| K16 | Riwayat hanya bisa dilihat pemiliknya, termasuk bagi admin | Hak akses minimum |
| K17 | Prediksi guest tidak disimpan (`predictions.user_id` wajib) | Riwayat adalah fitur akun |
| K18 | Model aktif ditentukan `model_activations`, bukan flag di `model_versions` | Sekaligus menyimpan riwayat aktivasi |
| K19 | `training_records` sekaligus antrean worker | Satu sumber status |

## Keterbatasan authentication

- Belum ada verifikasi email, reset password, atau ganti password.
- Registrasi memberi tahu bila email sudah terdaftar (409).
- Rate limit disimpan di memori: reset saat backend restart, dan hanya cocok untuk satu proses. Di Docker Desktop semua klien bisa terlihat dari satu IP.
- Akses lewat `http://<IP-LAN>` tidak bisa login karena cookie `Secure`; butuh HTTPS. Safari di `http://localhost` juga dapat menolak cookie `Secure`.
- Sesi kedaluwarsa dibersihkan saat diakses atau saat pemiliknya login lagi, bukan oleh job berkala.

## Catatan untuk tahap berikutnya

- Tahap 3 butuh `model/` dan `Data/` di container: ubah build context backend ke root atau mount read-only, dan tambahkan service `worker`.
- `POST /predictions` memakai `get_optional_session`: guest boleh, hasil disimpan hanya bila ada sesi.
- TanStack Query dan Recharts belum dipasang; ditambahkan saat benar-benar dipakai.
- HTTPS belum dikonfigurasi (menunggu keputusan deployment).

## Pertanyaan terbuka

1. ~~Siapa penggunanya?~~ Terjawab: guest, user terdaftar, admin.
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