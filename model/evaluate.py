"""Evaluasi model di data test: cetak hasil, simpan confusion matrix (PNG) dan tabel (CSV)."""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from sklearn.metrics import (ConfusionMatrixDisplay, accuracy_score,
                             classification_report, confusion_matrix, f1_score)

import config

CSV_ENC = "utf-8-sig"      # supaya Excel di Windows membaca file CSV dengan benar


def evaluate(model, X_test, y_test, filename="confusion_matrix_knn.png"):
    y_pred = model.predict(X_test)
    acc = accuracy_score(y_test, y_pred)
    f1 = f1_score(y_test, y_pred, average="macro")

    print(f"\nAkurasi   : {acc:.4f}")
    print(f"F1 (macro): {f1:.4f}\n")
    print(classification_report(y_test, y_pred, digits=4))

    os.makedirs(config.OUTPUT_DIR, exist_ok=True)
    tag = os.path.splitext(filename)[0].replace("confusion_matrix_", "")   # mis. "knn"

    # --- gambar confusion matrix ---
    fig, ax = plt.subplots(figsize=(8, 7))
    ConfusionMatrixDisplay.from_predictions(
        y_test, y_pred, ax=ax, xticks_rotation=45, cmap="Blues")
    ax.set_title(f"Confusion Matrix ({tag})")
    fig.tight_layout()
    path = os.path.join(config.OUTPUT_DIR, filename)
    fig.savefig(path, dpi=150)
    plt.close(fig)
    print(f"Confusion matrix disimpan di {path}")

    # --- tabel CSV ---
    report = pd.DataFrame(classification_report(
        y_test, y_pred, output_dict=True, zero_division=0)).T
    report.index.name = "kelas"
    report.to_csv(os.path.join(config.OUTPUT_DIR, f"classification_report_{tag}.csv"),
                  encoding=CSV_ENC)

    labels = sorted(set(y_test) | set(y_pred))
    cm = pd.DataFrame(confusion_matrix(y_test, y_pred, labels=labels),
                      index=[f"asli: {l}" for l in labels],
                      columns=[f"prediksi: {l}" for l in labels])
    cm.to_csv(os.path.join(config.OUTPUT_DIR, f"confusion_matrix_{tag}.csv"),
              encoding=CSV_ENC)

    pred = pd.DataFrame({"kelas_asli": y_test.to_numpy(), "kelas_prediksi": y_pred})
    pred["benar"] = pred["kelas_asli"] == pred["kelas_prediksi"]
    pred.to_csv(os.path.join(config.OUTPUT_DIR, f"predictions_{tag}.csv"),
                index=False, encoding=CSV_ENC)
    print(f"Tabel CSV disimpan di {config.OUTPUT_DIR} "
          f"(classification_report_{tag}, confusion_matrix_{tag}, predictions_{tag})")
    return acc, f1
