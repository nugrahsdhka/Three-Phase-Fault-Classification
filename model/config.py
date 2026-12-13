"""Konfigurasi terpusat: semua setting ada di sini biar gampang diubah."""

import os

MODEL_DIR = os.path.dirname(os.path.abspath(__file__))   # folder model/
ROOT_DIR = os.path.dirname(MODEL_DIR)                     # folder induk (berisi predict.py, Data/, output/)

DATA_PATH = os.path.join(ROOT_DIR, "Data", "classData.csv")
OUTPUT_DIR = os.path.join(ROOT_DIR, "output")

LABEL_COLS = ["G", "C", "B", "A"]               # urutan bit pada kode label
FEATURE_COLS = ["Ia", "Ib", "Ic", "Va", "Vb", "Vc"]   # kolom mentah dari CSV

# Pilihan fitur untuk model (lihat features.py):
#   "raw"      : 6 fitur mentah
#   "residual" : raw + I0 (Ia+Ib+Ic) + V0 (Va+Vb+Vc)
#   "extended" : residual + transformasi Clarke (alpha, beta) + |Ia|,|Ib|,|Ic|
FEATURE_SET = "raw"

# Semua kemungkinan gangguan, kode = [G C B A]
FAULT_NAMES = {
    "0000": "No Fault",
    # Single line to ground
    "1001": "LG (A-G)",
    "1010": "LG (B-G)",
    "1100": "LG (C-G)",
    # Line to line
    "0011": "LL (A-B)",
    "0110": "LL (B-C)",
    "0101": "LL (A-C)",
    # Double line to ground
    "1011": "LLG (A-B-G)",
    "1110": "LLG (B-C-G)",
    "1101": "LLG (A-C-G)",
    # Three phase
    "0111": "LLL (A-B-C)",
    "1111": "LLLG (A-B-C-G)",
}

# Augmentasi rotasi fasa (A->B->C->A) untuk melengkapi kombinasi fasa yang tidak ada di dataset
AUGMENT = True

TEST_SIZE = 0.2
RANDOM_STATE = 42
CV_FOLDS = 5

PARAM_GRID = {
    "knn__n_neighbors": [1, 3, 5, 7, 9, 11, 15],
    "knn__weights": ["uniform", "distance"],
    "knn__metric": ["euclidean", "manhattan"],
}
