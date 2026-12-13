"""Entry point: py model\\main.py

Tiap kali dijalankan, hasil disimpan di output/<tanggal_jam>/ :
  - summary.csv               : setting run + parameter terbaik + skor
  - class_distribution.csv    : jumlah data per kelas (asli / train / test)
  - classification_report_knn.csv, confusion_matrix_knn.csv, predictions_knn.csv
  - confusion_matrix_knn.png  : gambar confusion matrix
  - knn_model.joblib          : model terlatih
  - terminal.log              : salinan isi terminal
Selain itu, output/ringkasan_semua_run.csv menambah satu baris per run
buat membandingkan banyak run sekaligus.
"""
import os
import sys
import traceback
from datetime import datetime

import joblib
import pandas as pd

import config
from data_loader import build_target, get_split, load_data
from evaluate import CSV_ENC, evaluate
from logger import Tee, make_run_dir
from train_knn import train

BASE_OUTPUT_DIR = config.OUTPUT_DIR


def run():
    start = datetime.now()
    print("=" * 70)
    print("PENGATURAN RUN")
    print("=" * 70)
    print("Waktu run    :", start.strftime("%Y-%m-%d %H:%M:%S"))
    print("Folder output:", config.OUTPUT_DIR)
    print("FEATURE_SET  :", config.FEATURE_SET)
    print("AUGMENT      :", config.AUGMENT)
    print("TEST_SIZE    :", config.TEST_SIZE)
    print("RANDOM_STATE :", config.RANDOM_STATE)
    print("CV_FOLDS     :", config.CV_FOLDS)
    print("PARAM_GRID   :", config.PARAM_GRID)
    print("=" * 70, "\n")

    df = load_data()
    print("Shape data:", df.shape)
    y_all = build_target(df)
    print("\nDistribusi kelas:")
    print(y_all.value_counts())

    X_train, X_test, y_train, y_test = get_split(df)
    print(f"\nTrain: {len(X_train)} | Test: {len(X_test)}  (AUGMENT={config.AUGMENT})")
    print("\nDistribusi kelas train:")
    print(y_train.value_counts())

    dist = pd.concat({
        "jumlah_data_asli": y_all.value_counts(),
        "jumlah_train": y_train.value_counts(),
        "jumlah_test": y_test.value_counts(),
    }, axis=1).fillna(0).astype(int)
    dist.index.name = "kelas"
    dist.to_csv(os.path.join(config.OUTPUT_DIR, "class_distribution.csv"), encoding=CSV_ENC)

    grid = train(X_train, y_train)
    print("\nParameter terbaik :", grid.best_params_)
    print(f"F1 macro CV terbaik: {grid.best_score_:.4f}")

    acc, f1 = evaluate(grid.best_estimator_, X_test, y_test)

    model_path = os.path.join(config.OUTPUT_DIR, "knn_model.joblib")
    joblib.dump(grid.best_estimator_, model_path)
    print(f"Model disimpan di {model_path}")

    summary = pd.DataFrame([{
        "waktu_run": start.strftime("%Y-%m-%d %H:%M:%S"),
        "folder": os.path.basename(config.OUTPUT_DIR),
        "feature_set": config.FEATURE_SET,
        "augment": config.AUGMENT,
        "test_size": config.TEST_SIZE,
        "random_state": config.RANDOM_STATE,
        "cv_folds": config.CV_FOLDS,
        "n_train": len(X_train),
        "n_test": len(X_test),
        "best_n_neighbors": grid.best_params_["knn__n_neighbors"],
        "best_weights": grid.best_params_["knn__weights"],
        "best_metric": grid.best_params_["knn__metric"],
        "f1_macro_cv": round(grid.best_score_, 4),
        "akurasi_test": round(acc, 4),
        "f1_macro_test": round(f1, 4),
    }])
    summary.to_csv(os.path.join(config.OUTPUT_DIR, "summary.csv"),
                   index=False, encoding=CSV_ENC)

    master = os.path.join(BASE_OUTPUT_DIR, "ringkasan_semua_run.csv")
    summary.to_csv(master, mode="a", header=not os.path.exists(master),
                   index=False, encoding=CSV_ENC)
    print(f"Ringkasan disimpan di {os.path.join(config.OUTPUT_DIR, 'summary.csv')} "
          f"dan ditambahkan ke {master}")


def main():
    # Modul lain (evaluate dll.) membaca config.OUTPUT_DIR saat dipanggil,
    # jadi cukup diarahkan ke folder run ini.
    config.OUTPUT_DIR = make_run_dir(BASE_OUTPUT_DIR)
    run_dir = config.OUTPUT_DIR

    log_file = open(os.path.join(run_dir, "terminal.log"), "w", encoding="utf-8")
    orig_out, orig_err = sys.stdout, sys.stderr
    sys.stdout, sys.stderr = Tee(orig_out, log_file), Tee(orig_err, log_file)
    failed = False
    try:
        run()
    except Exception:
        traceback.print_exc()
        failed = True
    finally:
        sys.stdout, sys.stderr = orig_out, orig_err
        log_file.close()

    print(f"\nSemua hasil run disimpan di: {run_dir}")
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
