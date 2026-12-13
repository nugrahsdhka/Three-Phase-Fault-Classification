# PhaseGuard — Progress

Terakhir diperbarui: 14 Desember 2026 · Basis: commit `53062ec`

## Tahap selesai

- [x] **Tahap 0 — Audit dan perencanaan**
  - [x] Inspeksi seluruh file repository
  - [x] Audit pipeline ML, dataset, dan label
  - [x] Reproduksi `main.py`, `compare_features.py`, `check_generalization.py`, `clasify.py` pada salinan kerja
  - [x] Arsitektur, database, API, pemetaan fitur
  - [x] Kedua dokumen dibuat

## Belum dikerjakan

- [ ] Tahap 1 — Fondasi (Compose, FastAPI, React, PostgreSQL, Alembic)
- [ ] Tahap 2 — Authentication dan layout
- [ ] Tahap 3 — Inti ML, worker, registry
- [ ] Tahap 4 — Fault Detection
- [ ] Tahap 5 — Prediction History + ekspor
- [ ] Tahap 6 — Model Performance + About
- [ ] Tahap 7 — Dataset Explorer
- [ ] Tahap 8 — Dashboard
- [ ] Tahap 9 — Model Management
- [ ] Tahap 10 — Settings, hardening, E2E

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

## Keputusan teknis (usulan, menunggu persetujuan)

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