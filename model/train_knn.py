"""Bangun pipeline (scaling + KNN) dan cari hyperparameter terbaik pakai GridSearchCV."""
from sklearn.model_selection import GridSearchCV, StratifiedKFold
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

import config


def build_pipeline():
    # Scaling WAJIB buat KNN: arus (~ratusan) vs tegangan (~0.x) beda skala jauh,
    # tanpa scaling jarak cuma didominasi Ia/Ib/Ic.
    # Scaler ada di dalam pipeline supaya di-fit hanya pada data latih (tiap fold CV).
    return Pipeline([
        ("scaler", StandardScaler()),
        ("knn", KNeighborsClassifier()),
    ])


def train(X_train, y_train):
    cv = StratifiedKFold(n_splits=config.CV_FOLDS, shuffle=True,
                         random_state=config.RANDOM_STATE)
    grid = GridSearchCV(
        build_pipeline(),
        param_grid=config.PARAM_GRID,
        cv=cv,
        scoring="f1_macro",
        n_jobs=-1,
        verbose=1,
    )
    grid.fit(X_train, y_train)
    return grid
