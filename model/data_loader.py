"""Load CSV, bikin target multi-kelas dari G,C,B,A, lalu split train/test."""
import pandas as pd
from sklearn.model_selection import train_test_split

import config
from augment import augment
from features import build_features


def load_data(path=config.DATA_PATH):
    df = pd.read_csv(path)
    df = df.loc[:, ~df.columns.str.startswith("Unnamed")]
    return df


def build_target(df):
    """Gabung G,C,B,A jadi satu string, mis. 1,0,0,1 -> '1001' -> 'LG (A-G)'."""
    code = df[config.LABEL_COLS].astype(int).astype(str).agg("".join, axis=1)
    return code.map(lambda c: config.FAULT_NAMES.get(c, f"Unknown ({c})"))


def get_split(df):
    """
    Split DULU, baru augmentasi. Kalau dibalik, hasil rotasi dari satu baris bisa
    masuk train sementara aslinya masuk test (data leakage).
    """
    train_df, test_df = train_test_split(
        df,
        test_size=config.TEST_SIZE,
        random_state=config.RANDOM_STATE,
        stratify=build_target(df),
    )
    if config.AUGMENT:
        train_df = augment(train_df)
        test_df = augment(test_df)

    X_train, y_train = build_features(train_df), build_target(train_df)
    X_test, y_test = build_features(test_df), build_target(test_df)
    return X_train, X_test, y_train, y_test
