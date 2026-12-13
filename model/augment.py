"""
Augmentasi rotasi fasa.

Dataset asli cuma punya satu kombinasi fasa per jenis gangguan (LG hanya A-G,
LL hanya B-C, LLG hanya A-B-G). Pada sistem tiga fasa yang simetris, gangguan
di fasa lain adalah versi "diputar" dari gangguan itu:

    rotasi k=1 : A -> B, B -> C, C -> A   (A-G jadi B-G)
    rotasi k=2 : A -> C, B -> A, C -> B   (A-G jadi C-G)

Rotasi dilakukan pada FITUR (Ia,Ib,Ic dan Va,Vb,Vc) dan LABEL (A,B,C) sekaligus,
sedangkan bit G (ground) tidak berubah.
Gangguan simetris (No Fault, LLL, LLLG) tidak diputar karena hasilnya sama saja.
"""
import numpy as np
import pandas as pd

import config


def _rotate_triplet(arr, k):
    """arr kolom [fasa A, fasa B, fasa C]; isi fasa i dipindah ke fasa (i+k)%3."""
    out = np.empty_like(arr)
    for i in range(3):
        out[:, (i + k) % 3] = arr[:, i]
    return out


def rotate(df, k):
    I = _rotate_triplet(df[["Ia", "Ib", "Ic"]].to_numpy(), k)
    V = _rotate_triplet(df[["Va", "Vb", "Vc"]].to_numpy(), k)
    L = _rotate_triplet(df[["A", "B", "C"]].to_numpy(), k)

    out = df.copy()
    out[["Ia", "Ib", "Ic"]] = I
    out[["Va", "Vb", "Vc"]] = V
    out[["A", "B", "C"]] = L
    return out


def augment(df):
    """Kembalikan df asli + versi rotasi k=1,2 (hanya untuk gangguan asimetris)."""
    asym = ~((df["A"] == df["B"]) & (df["B"] == df["C"]))
    base = df[asym]
    parts = [df, rotate(base, 1), rotate(base, 2)]
    return pd.concat(parts, ignore_index=True)
