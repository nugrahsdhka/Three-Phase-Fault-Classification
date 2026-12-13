"""
Feature engineering. Dipanggil SETELAH split dan augmentasi, jadi fitur turunan
selalu dihitung dari kolom mentah (Ia..Vc) yang sudah benar fasanya.

Kenapa fitur ini membantu KNN:
- I0 = Ia+Ib+Ic dan V0 = Va+Vb+Vc : komponen urutan nol. Nol saat sistem seimbang,
  muncul saat ada jalur ke ground (penanda utama LL vs LLG, LLL vs LLLG).
- Transformasi Clarke (alpha, beta): ubah 3 fasa jadi vektor 2D. Ini bentuk
  instan dari komponen simetris, jadi pola "arah" gangguan lebih jelas.
- |Ia|,|Ib|,|Ic| : besar arus per fasa tanpa tanda, membedakan fasa yang terlibat
  dari yang tidak, apa pun posisinya di siklus sinus.
"""
import numpy as np

import config

SQRT3 = np.sqrt(3.0)


def build_features(df, feature_set=None):
    feature_set = feature_set or config.FEATURE_SET
    if feature_set not in ("raw", "residual", "extended"):
        raise ValueError(f"FEATURE_SET tidak dikenal: {feature_set}")

    out = df[config.FEATURE_COLS].copy()

    if feature_set in ("residual", "extended"):
        out["I0"] = df["Ia"] + df["Ib"] + df["Ic"]
        out["V0"] = df["Va"] + df["Vb"] + df["Vc"]

    if feature_set == "extended":
        out["I_alpha"] = (2 * df["Ia"] - df["Ib"] - df["Ic"]) / 3
        out["I_beta"] = (df["Ib"] - df["Ic"]) / SQRT3
        out["V_alpha"] = (2 * df["Va"] - df["Vb"] - df["Vc"]) / 3
        out["V_beta"] = (df["Vb"] - df["Vc"]) / SQRT3
        for p in ("a", "b", "c"):
            out[f"absI{p}"] = df[f"I{p}"].abs()

    return out
