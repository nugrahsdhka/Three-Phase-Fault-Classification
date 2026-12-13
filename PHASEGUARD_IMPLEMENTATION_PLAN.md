# PhaseGuard — Implementation Plan

**Intelligent Three-Phase Electrical Fault Detection and Classification System**

- Repository dasar: https://github.com/nugrahsdhka/Three-Phase-Fault-Classification (commit `53062ec`)
- Status dokumen: tahap perencanaan. Belum ada kode aplikasi.
- Semua bagian arsitektur, database, dan API di bawah adalah **usulan**, belum ada di repository.

---

## 1. Kondisi Repository Saat Ini

```text
.
├── .gitignore                  # hanya "/output"
├── README.md
├── clasify.py                  # CLI prediksi interaktif (README menyebutnya predict.py)
├── Data/classData.csv          # 7.861 baris × 10 kolom
└── model/
    ├── config.py               # konfigurasi terpusat
    ├── data_loader.py          # load, target, split
    ├── augment.py              # rotasi fasa
    ├── features.py             # raw / residual / extended
    ├── train_knn.py            # Pipeline + GridSearchCV
    ├── evaluate.py             # metrik, confusion matrix, CSV
    ├── logger.py               # folder run + tee log
    ├── main.py                 # entry point training
    ├── compare_features.py     # eksperimen 3 set fitur
    ├── check_generalization.py # eksperimen tanpa augmentasi
    ├── requirements.txt        # tanpa versi
    └── __pycache__/*.pyc       # ikut ter-commit
```

**Tidak tersedia:** model terlatih, notebook, unit test, Dockerfile, konfigurasi deployment, web/API, file LICENSE.

Teknologi yang terbukti dipakai: Python, pandas, NumPy, scikit-learn, matplotlib, joblib.

---

## 2. Audit Machine Learning

### 2.1 Data

| Item | Nilai |
|---|---|
| Baris / kolom | 7.861 / 10 (`G,C,B,A,Ia,Ib,Ic,Va,Vb,Vc`) |
| Nilai kosong | 0 |
| Baris duplikat (penuh / fitur) | 0 / 0 |
| Rentang arus | ±901 |
| Rentang tegangan | ±0,63 |
| Satuan | Tidak didokumentasikan (komentar di `clasify.py`: arus "~ratusan", tegangan "~per-unit") |
| Asal dataset | Tidak didokumentasikan |
| Kolom waktu | Tidak ada. Baris tiap kelas tersusun dalam satu blok berurutan |
| SHA-256 | `cb9379e01f23f2e7bf5e22ae4742729cb65493923592ffbf7af66c5664265a67` |

### 2.2 Label dan mapping kelas

Kode 4 bit dengan urutan **G C B A** (`config.LABEL_COLS`). Perhatikan: fasa ditulis terbalik (C, B, A), sedangkan fitur berurutan A, B, C.

| Kode | Kelas | Di dataset asli |
|---|---|---:|
| 0000 | No Fault | 2.365 |
| 1001 | LG (A-G) | 1.129 |
| 1010 | LG (B-G) | 0 |
| 1100 | LG (C-G) | 0 |
| 0011 | LL (A-B) | 0 |
| 0110 | LL (B-C) | 1.004 |
| 0101 | LL (A-C) | 0 |
| 1011 | LLG (A-B-G) | 1.134 |
| 1110 | LLG (B-C-G) | 0 |
| 1101 | LLG (A-C-G) | 0 |
| 0111 | LLL (A-B-C) | 1.096 |
| 1111 | LLLG (A-B-C-G) | 1.133 |

Hanya **6 dari 12 kelas** yang punya data asli. Enam lainnya dibentuk oleh augmentasi.

### 2.3 Alur pipeline

1. `load_data()` membaca CSV dan membuang kolom `Unnamed*`.
2. `build_target()` menggabungkan G,C,B,A menjadi nama kelas. Kode tak dikenal menjadi `Unknown (xxxx)`.
3. `train_test_split`: `test_size=0.2`, `random_state=42`, stratified. Hasil: 6.288 train / 1.573 test.
4. `augment()` diterapkan **setelah split**, terpisah pada train dan test. Rotasi k=1 (A→B→C→A) dan k=2 untuk gangguan asimetris; bit G tetap. Hasil: 11.514 train / 2.881 test.
5. `build_features()`.
6. `Pipeline(StandardScaler → KNeighborsClassifier)`.
7. `GridSearchCV`: `StratifiedKFold(5, shuffle=True, random_state=42)`, `scoring="f1_macro"`, `n_jobs=-1`.
8. Evaluasi pada test set, simpan `knn_model.joblib` dan laporan ke `output/<timestamp>/`.

### 2.4 Feature set

| Set | Jumlah | Isi (urutan kolom penting) |
|---|---:|---|
| `raw` (default) | 6 | Ia, Ib, Ic, Va, Vb, Vc |
| `residual` | 8 | raw + I0 = Ia+Ib+Ic, V0 = Va+Vb+Vc |
| `extended` | 15 | residual + I_alpha, I_beta, V_alpha, V_beta, absIa, absIb, absIc |

`I_alpha = (2Ia − Ib − Ic)/3`, `I_beta = (Ib − Ic)/√3`, sama untuk tegangan.

### 2.5 KNN, hyperparameter, voting, jarak

- Implementasi: `sklearn.neighbors.KNeighborsClassifier` (bukan implementasi buatan sendiri).
- Grid: `n_neighbors` {1,3,5,7,9,11,15}, `weights` {uniform, distance}, `metric` {euclidean, manhattan}.
- Terpilih pada run reproduksi: **k=1, euclidean, uniform**, F1 macro CV 0,9116. Algoritma internal: `kd_tree`, 11.514 sampel.
- Jarak dihitung di **ruang fitur terstandardisasi**: `z = (x − mean_train) / scale_train`.
- Voting: `uniform` = satu tetangga satu suara; `distance` = bobot 1/jarak. `predict_proba` adalah proporsi suara berbobot, bukan probabilitas terkalibrasi.
- Dengan **k=1**, suara selalu 100% untuk satu kelas. UI tidak boleh menyajikannya sebagai "confidence".

### 2.6 Hasil run reproduksi

Dijalankan 14 Des 2026 pada salinan kerja, tanpa perubahan kode. Python 3.13.18, scikit-learn 1.9.1, NumPy 2.5.3, pandas 3.0.5.

| Evaluasi | Baris | Akurasi | F1 macro |
|---|---:|---:|---:|
| Test augmented (keluaran `main.py`) | 2.881 | 0,9292 | 0,9230 |
| Test hanya baris asli (diagnostik audit) | 1.573 | 0,8792 | 0,860 (rata-rata 6 kelas asli) |

| Kelas | Precision | Recall | F1 | Support |
|---|---:|---:|---:|---:|
| LG (A-G) / (B-G) / (C-G) | 0,9784 | 1,0000 | 0,9891 | 226 |
| LL (A-B) | 0,9517 | 0,9801 | 0,9657 | 201 |
| LL (A-C), LL (B-C) | 1,0000 | 1,0000 | 1,0000 | 201 |
| LLG (3 variasi) | 1,0000 | 0,9780 | 0,9889 | 227 |
| LLL (A-B-C) | 0,5721 | 0,5434 | 0,5574 | 219 |
| LLLG (A-B-C-G) | 0,6121 | 0,6256 | 0,6187 | 227 |
| No Fault | 1,0000 | 1,0000 | 1,0000 | 473 |

Confusion matrix (kesalahan saja):

| Asli → Prediksi | Jumlah |
|---|---:|
| LLL → LLLG | 90 |
| LLLG → LLL | 85 |
| LLL → LL (A-B) | 10 |
| LLG (tiap variasi) → LG | 5 × 3 |
| LL (A-B) → LLL | 4 |

Perbandingan fitur (`compare_features.py`):

| Set | k | metric | Akurasi | F1 macro | F1 LLL | F1 LLLG |
|---|---:|---|---:|---:|---:|---:|
| raw | 1 | euclidean | 0,9292 | 0,9230 | 0,5574 | 0,6187 |
| residual | 3 | manhattan | 0,9118 | 0,9041 | 0,5239 | 0,5475 |
| extended | 3 | manhattan | 0,9059 | 0,8974 | 0,4615 | 0,5133 |

> Angka-angka ini hanya dokumentasi audit. Aplikasi **tidak boleh meng-hardcode** metrik; semua metrik dibaca dari artefak model aktif.

### 2.7 Masalah yang ditemukan

| # | Tingkat | Temuan | Penanganan di PhaseGuard |
|---|---|---|---|
| M1 | Tinggi | 6 kelas sepenuhnya sintetis. Rotasi mengasumsikan sistem simetris; belum divalidasi dengan data asli fasa lain | Tandai kelas "augmented-only" di UI |
| M2 | Tinggi | LLL dan LLLG sering tertukar (F1 0,56 / 0,62) | Peringatan pada hasil prediksi |
| M3 | Tinggi | Split acak pada data berurutan: 96,2% baris test punya baris tetangga (urutan file) di train. Holdout blok berurutan memberi hasil berbeda (akurasi ±0,95; F1 LLL/LLLG ±0,84; per fold 0,75–1,00). Penyebab belum diselidiki | Jangan klaim sebagai performa lapangan; selidiki terpisah |
| M4 | Sedang | `check_generalization.py` menghasilkan 0,0000 **secara konstruksi**: model dilatih pada 6 kelas asli, diuji pada 6 label yang tidak pernah ada di data latih | Jangan tampilkan sebagai "skor generalisasi" |
| M5 | Sedang | Augmentasi dilakukan sebelum fold CV, sehingga satu baris dan rotasinya bisa berada di fold berbeda (labelnya berbeda, dampak belum diukur) | Catat; jangan ubah tanpa eksperimen |
| M6 | Sedang | `test set` ikut diaugmentasi: 1.308 dari 2.881 baris adalah salinan rotasi | Tampilkan juga metrik baris asli |
| M7 | Rendah | Komentar `features.py` memperkirakan fitur turunan membantu, tetapi `residual`/`extended` lebih rendah pada run ini | Pertahankan default `raw` |
| E1 | Sedang | README menyebut `predict.py`; file sebenarnya `clasify.py` | Dokumentasikan; perbaikan menunggu persetujuan |
| E2 | Sedang | `clasify.py` crash pada input `nan` | Validasi angka berhingga di API |
| E3 | Rendah | Catatan "F1 ~0.5-0.6" di `clasify.py` di-hardcode | Di web, ambil dari laporan model aktif |
| E4 | Sedang | `requirements.txt` tanpa versi; run tidak mencatat versi library atau hash dataset | Pin versi; simpan di registry |
| E5 | Rendah | `__pycache__` ter-commit (ukuran sumber di header cocok dengan file `.py`) | Bersihkan bila disetujui |
| E6 | Perlu cek | Tidak ada LICENSE; asal dataset tidak disebut | Konfirmasi hak pakai sebelum publikasi |

---

## 3. Arsitektur Target

### 3.1 Gambaran umum

```mermaid
flowchart LR
  B[Browser] --> N[frontend: Nginx + React build]
  N -- /api --> A[backend: FastAPI]
  A --> P[(PostgreSQL)]
  W[worker: training] --> P
  A -- baca --> V[(volume artifacts)]
  W -- tulis --> V
  A -- read-only --> D[Data/ + model/]
  W -- read-only --> D
```

- Satu origin (Nginx mem-proxy `/api`), sehingga cookie sederhana dan CORS tidak diperlukan di produksi.
- Training berjalan di proses `worker` terpisah. Antrean memakai tabel `training_jobs` (`FOR UPDATE SKIP LOCKED`), tanpa Redis/Celery.
- Service Compose: `db`, `migrate` (sekali jalan), `backend`, `worker`, `frontend`.

### 3.2 Teknologi

| Lapisan | Pilihan |
|---|---|
| Backend | FastAPI, Pydantic v2, pydantic-settings, Uvicorn |
| ORM / migrasi | SQLAlchemy 2.x, Alembic, psycopg 3 |
| Auth | Sesi server-side, Argon2id |
| Frontend | React, TypeScript, Vite, React Router, TanStack Query |
| Styling | Tailwind CSS |
| Grafik | Recharts |
| Test | pytest, httpx, Vitest, Testing Library, Playwright |
| Deployment | Docker Compose |

Versi dipatok saat Tahap 1 (lockfile).

### 3.3 Struktur proyek yang direkomendasikan

```text
.
├── Data/  model/  clasify.py  README.md      # TETAP, tidak dipindah
├── backend/
│   ├── Dockerfile  pyproject.toml  alembic.ini
│   ├── alembic/versions/
│   ├── app/
│   │   ├── main.py
│   │   ├── core/          # settings, security, logging, errors
│   │   ├── api/v1/        # auth, predictions, models, dataset, dashboard, settings, exports
│   │   ├── schemas/       # Pydantic
│   │   ├── db/            # engine, session, models/
│   │   ├── services/      # auth, prediction, history, registry, dataset, dashboard, export
│   │   └── ml/
│   │       ├── legacy.py     # satu-satunya pintu import dari model/
│   │       ├── inference.py  # load artefak, predict, neighbors
│   │       ├── training.py   # wrapper training
│   │       └── artifacts.py  # hash, metadata, baca laporan CSV
│   ├── worker/run.py
│   └── tests/
├── frontend/
│   ├── Dockerfile  nginx.conf  package.json  vite.config.ts
│   └── src/
│       ├── app/           # router, providers, guard
│       ├── api/           # client, tipe (dari OpenAPI), hooks
│       ├── pages/         # Login, Dashboard, Detect, History, Performance,
│       │                  # Dataset, About, Models, Settings
│       ├── components/    # Layout, DataTable, StatCard, ConfusionMatrix,
│       │                  # MeasurementForm, FaultBadge, NeighborTable,
│       │                  # EmptyState, ErrorState, ExportButton, ConfirmDialog
│       └── lib/
├── docker-compose.yml  .env.example  .dockerignore
└── PHASEGUARD_IMPLEMENTATION_PLAN.md  PHASEGUARD_PROGRESS.md
```

### 3.4 Integrasi ML tanpa mengubah kode lama

- `model/` memakai import datar (`import config`, `import features`). Hanya `ml/legacy.py` yang menambahkan `model/` ke `sys.path`. Paket backend tidak boleh punya modul top-level bernama `config`, `features`, `logger`, atau `evaluate`.
- Inference memanggil `build_features(df, feature_set)` yang asli, lalu `pipeline.predict`. Tidak ada penulisan ulang rumus.
- Training: worker menjalankan subprocess pembungkus yang (1) meng-`import config`, (2) menimpa atribut yang diizinkan, (3) baru meng-`import main` dan memanggil `main.main()`. Urutan ini penting karena `main.BASE_OUTPUT_DIR` ditetapkan saat import.
- `load_data(path=config.DATA_PATH)` mengikat default saat definisi, jadi mengganti `config.DATA_PATH` tidak berpengaruh. Tahap awal hanya memakai dataset asli.
- `main.py` mengubah `config.OUTPUT_DIR` dan `sys.stdout`, sehingga **tidak boleh** dipanggil di dalam proses API.
- Setelah training, pembungkus memanggil `get_split()` sekali lagi (deterministik) untuk menyimpan data referensi tetangga (`X_train`, `y_train`, penanda asli/rotasi).

### 3.5 Tetangga terdekat

```python
Z = pipeline[:-1].transform(X)
dist, idx = pipeline[-1].kneighbors(Z, n_neighbors=n)
```

UI memisahkan dua hal: **suara model** (k milik model) dan **tetangga untuk inspeksi** (n untuk tampilan, tidak memengaruhi prediksi). Tetangga hasil rotasi diberi label "sintetis".

### 3.6 Model registry

- Repository tidak menyertakan model. Saat instalasi pertama, admin menjalankan job bootstrap dengan konfigurasi default.
- Tiap versi menyimpan: path, SHA-256, feature set, hyperparameter, versi library, hash dataset, metrik, status.
- Tepat satu model `active`. Aktivasi manual oleh admin.
- **Upload file model tidak diizinkan.** `joblib.load` dapat menjalankan kode arbitrer; hanya artefak buatan worker dengan hash cocok yang dimuat.

### 3.7 Autentikasi

- Token sesi acak di cookie `HttpOnly`, `Secure`, `SameSite=Lax`; database hanya menyimpan hash-nya.
- Argon2id; rotasi sesi saat login; kedaluwarsa idle dan absolut; logout menghapus sesi.
- CSRF token di header untuk semua request yang mengubah data.
- Rate limit login; pesan gagal yang generik.
- Role `admin` dan `user`. Tanpa registrasi publik; admin pertama dibuat lewat perintah CLI.
- `Secure` dapat dimatikan hanya untuk pengembangan lokal via environment.

---

## 4. Desain Database Awal

| Tabel | Kolom utama |
|---|---|
| `users` | id (uuid), email unik, password_hash, role, is_active, preferences (jsonb), created_at, updated_at |
| `sessions` | id, user_id FK, token_hash unik, csrf_token, created_at, last_seen_at, expires_at |
| `model_versions` | id, name, artifact_path, artifact_sha256, dataset_sha256, feature_set, params (jsonb), metrics (jsonb), library_versions (jsonb), is_active, created_by FK, created_at |
| `training_jobs` | id, status (queued/running/succeeded/failed), requested_config (jsonb), model_version_id FK null, log_path, error, created_by FK, created_at, started_at, finished_at |
| `predictions` | id, user_id FK, model_version_id FK, ia, ib, ic, va, vb, vc (double), label, code, votes (jsonb), neighbors (jsonb), warnings (jsonb), created_at |
| `audit_logs` | id, user_id FK, action, target_type, target_id, detail (jsonb), created_at |

Constraint dan indeks: partial unique index `model_versions(is_active) WHERE is_active`; indeks `predictions(user_id, created_at DESC)` dan `predictions(label)`. Model yang dirujuk prediksi tidak boleh dihapus.

Dataset **tidak** diimpor ke database; CSV tetap sumber tunggal dan dibaca read-only.

---

## 5. Desain API Awal (`/api/v1`)

| Method & path | Fungsi | Akses |
|---|---|---|
| POST `/auth/login`, POST `/auth/logout` | Sesi | publik / login |
| GET `/auth/me` | Pengguna + CSRF token | login |
| POST `/auth/password` | Ganti password | login |
| POST `/predictions` | Prediksi + simpan | login |
| GET `/predictions`, GET `/predictions/{id}` | Riwayat (filter kelas, tanggal, model; paginasi) | milik sendiri; admin semua |
| DELETE `/predictions/{id}` | Hapus riwayat | pemilik / admin |
| GET `/dashboard/summary` | Ringkasan | login |
| GET `/models/active`, `/models/active/performance` | Info dan metrik model aktif | login |
| GET `/models`, GET `/models/{id}` | Daftar, detail | admin |
| POST `/models/{id}/activate` | Aktivasi | admin |
| POST `/training-jobs`, GET `/training-jobs[/{id}]` | Training | admin |
| GET `/dataset/summary`, `/dataset/rows`, `/dataset/distributions` | Eksplorasi read-only | login |
| GET/PATCH `/settings` | Preferensi | login |
| GET/POST/PATCH `/users` | Kelola pengguna | admin |
| GET `/exports/predictions.csv` | Ekspor riwayat | login |
| GET `/exports/models/{id}/{report}` | Laporan CSV/PNG | login |
| GET `/health` | Health check | publik |

Contoh:

```json
POST /api/v1/predictions
{"ia": -151.29, "ib": -9.68, "ic": 85.80, "va": 0.40, "vb": -0.13, "vc": -0.27}

{"id": "…", "label": "LG (A-G)", "code": "1001",
 "votes": [{"label": "LG (A-G)", "share": 1.0}],
 "model": {"id": "…", "feature_set": "raw", "k": 1},
 "neighbors": [{"label": "…", "distance": 0.0, "synthetic": false}],
 "warnings": []}
```

Aturan: keenam input wajib dan berhingga (tolak NaN/inf). Peringatan mengikuti `clasify.py`: |z| > 4, dan label LLL/LLLG.

---

## 6. Pemetaan Fitur

| # | Fitur | Isi | Sumber data | Halaman / API | Bergantung pada |
|---|---|---|---|---|---|
| 9 | Authentication | Login, logout, role, proteksi route | `users`, `sessions` | Login / `auth` | DB |
| 7 | Model Management | Training, daftar versi, aktivasi, log | `model/`, registry | Models / `models`, `training-jobs` | 9, worker |
| 2 | Fault Detection | Form 6 input, hasil, suara, tetangga, peringatan | model aktif | Detect / `predictions` | 9, 7 (registry + bootstrap) |
| 3 | Prediction History | Tabel, filter, detail | `predictions` | History / `predictions` | 2 |
| 4 | Model Performance | Akurasi, F1, per kelas, confusion matrix, distribusi | laporan run | Performance / `models/active/performance` | 7 |
| 5 | Dataset Explorer | Tabel paginasi, distribusi kelas, histogram, scatter | `classData.csv` | Dataset / `dataset` | 9 |
| 6 | About the Model | KNN, fitur, mapping, augmentasi, keterbatasan | registry + konten statis | About / `models/active` | 7 |
| 1 | Dashboard | Jumlah prediksi, sebaran hasil, model aktif, aktivitas terbaru | agregasi DB + registry | Dashboard / `dashboard` | 2, 3, 4 |
| 8 | Settings | Ganti password, preferensi tampilan, kelola user (admin) | `users` | Settings / `settings`, `users` | 9 |
| 10 | Export | CSV riwayat, CSV/PNG laporan model | DB + artefak | tombol di History/Performance / `exports` | 3, 4 |

Semua halaman wajib punya state kosong/gagal yang jujur (misalnya "Belum ada model aktif"), tanpa data contoh.

---

## 7. Tahapan Implementasi

| Tahap | Lingkup | Selesai jika |
|---|---|---|
| 0 | Audit dan perencanaan | **Selesai** |
| 1 | Fondasi: struktur, Compose, FastAPI, Vite, Tailwind, PostgreSQL, Alembic, versi dipatok | `docker compose up` sehat; migrasi jalan |
| 2 | Authentication dan layout aplikasi | Test login, logout, CSRF, role lulus |
| 3 | Inti ML: adapter, worker bootstrap, registry, inference, tetangga | Test paritas: prediksi API = pipeline asli pada seluruh test set |
| 4 | Fault Detection | Alur input → hasil → tersimpan |
| 5 | Prediction History + ekspor CSV | Filter, paginasi, isolasi antar user teruji |
| 6 | Model Performance + About + ekspor laporan | Angka UI = CSV artefak |
| 7 | Dataset Explorer | Hash dataset tidak berubah; agregasi teruji |
| 8 | Dashboard | Semua angka berasal dari DB/artefak |
| 9 | Model Management (UI training dan aktivasi) | Job gagal/sukses tercatat; model aktif aman |
| 10 | Settings, hardening, E2E, dokumentasi deployment | E2E lulus; checklist keamanan |

Urutan ini membangun mesin registry di Tahap 3 (prasyarat prediksi), sedangkan UI Model Management baru di Tahap 9.

### Di luar lingkup awal (tidak diminta atau belum didukung repository)

Prediksi batch/upload CSV, data real-time dari sensor, algoritma selain KNN, upload dataset atau model.