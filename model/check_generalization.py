"""
Eksperimen buat laporan: apa yang terjadi kalau model dilatih HANYA di data asli
(tanpa augmentasi) lalu diuji pada gangguan di fasa lain (B-G, C-G, A-B, dst.)?

Jalankan: py model\\check_generalization.py
"""
from sklearn.model_selection import train_test_split

import config
from augment import rotate
from data_loader import build_target, load_data
from evaluate import evaluate
from features import build_features
from train_knn import build_pipeline

import pandas as pd


def main():
    df = load_data()
    train_df, test_df = train_test_split(
        df, test_size=config.TEST_SIZE, random_state=config.RANDOM_STATE,
        stratify=build_target(df))

    asym = ~((test_df["A"] == test_df["B"]) & (test_df["B"] == test_df["C"]))
    rotated_test = pd.concat([rotate(test_df[asym], 1), rotate(test_df[asym], 2)])

    model = build_pipeline().set_params(knn__n_neighbors=5)
    model.fit(build_features(train_df), build_target(train_df))

    print("Dilatih tanpa augmentasi, diuji pada fasa yang belum pernah dilihat:")
    evaluate(model, build_features(rotated_test), build_target(rotated_test),
             filename="confusion_matrix_generalization.png")


if __name__ == "__main__":
    main()
