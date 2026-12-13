"""
Bandingkan raw vs residual vs extended dengan pipeline yang sama.
Jalankan: py model\\compare_features.py   -> hasil tabel + output/compare_features.csv
"""
import os

import pandas as pd
from sklearn.metrics import accuracy_score, classification_report

import config
from data_loader import get_split, load_data
from train_knn import train


def main():
    df = load_data()
    rows = []
    for fs in ["raw", "residual", "extended"]:
        config.FEATURE_SET = fs
        X_train, X_test, y_train, y_test = get_split(df)
        grid = train(X_train, y_train)
        y_pred = grid.best_estimator_.predict(X_test)
        rep = classification_report(y_test, y_pred, output_dict=True, zero_division=0)
        rows.append({
            "fitur": fs,
            "n_fitur": X_train.shape[1],
            "k": grid.best_params_["knn__n_neighbors"],
            "metric": grid.best_params_["knn__metric"],
            "akurasi": accuracy_score(y_test, y_pred),
            "f1_macro": rep["macro avg"]["f1-score"],
            "f1_LLL": rep["LLL (A-B-C)"]["f1-score"],
            "f1_LLLG": rep["LLLG (A-B-C-G)"]["f1-score"],
        })

    res = pd.DataFrame(rows).round(4)
    print("\n=== PERBANDINGAN SET FITUR ===")
    print(res.to_string(index=False))
    os.makedirs(config.OUTPUT_DIR, exist_ok=True)
    res.to_csv(os.path.join(config.OUTPUT_DIR, "compare_features.csv"), index=False)


if __name__ == "__main__":
    main()
