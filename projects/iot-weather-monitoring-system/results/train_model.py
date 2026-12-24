import pandas as pd
import numpy as np
import joblib

from collections import Counter

from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    classification_report,
    confusion_matrix
)

from sklearn.model_selection import TimeSeriesSplit
from imblearn.over_sampling import SMOTE

# =====================================================
# LOAD DATASET
# =====================================================

print("="*60)
print("MEMBACA DATASET")
print("="*60)

df = pd.read_csv(
    "train_model/dataset_cuaca_labeled.csv",
    sep=";"
)

df["dt"] = pd.to_datetime(
    df["created_at"],
    format="%d/%m/%Y %H:%M"
)

df = df.sort_values("dt").reset_index(drop=True)

# =====================================================
# PARAMETER
# =====================================================

INTERVAL_SENSOR = 2
PREDIKSI_MENIT = 30

HORIZON = PREDIKSI_MENIT // INTERVAL_SENSOR

print(f"Horizon = {HORIZON}")

# =====================================================
# FITUR WAKTU
# =====================================================

df["hour"] = df["dt"].dt.hour
df["minute"] = df["dt"].dt.minute

# =====================================================
# SENSOR
# =====================================================

sensor_cols = [
    "Suhu",
    "Kelembapan",
    "Tekanan_Udara",
    "Intensitas_Cahaya"
]

# =====================================================
# LAG FEATURE
# =====================================================

LAGS = [5, 15]

for col in sensor_cols:

    for lag in LAGS:

        df[f"{col}_lag_{lag}"] = (
            df[col].shift(lag)
        )

        df[f"{col}_delta_{lag}"] = (
            df[col] - df[col].shift(lag)
        )

# =====================================================
# ROLLING MEAN
# =====================================================

for col in sensor_cols:

    df[f"{col}_roll_mean_15"] = (
        df[col]
        .rolling(window=15)
        .mean()
    )

# =====================================================
# TARGET
# =====================================================

df["status_future"] = (
    df["status"]
    .shift(-HORIZON)
)

# =====================================================
# HAPUS NAN
# =====================================================

df.replace(
    [np.inf, -np.inf],
    np.nan,
    inplace=True
)

df.dropna(inplace=True)

df.reset_index(
    drop=True,
    inplace=True
)

print("\nShape Dataset:")
print(df.shape)

# =====================================================
# ENCODE LABEL
# =====================================================

le = LabelEncoder()

df["target"] = le.fit_transform(
    df["status_future"]
)

print("\nMapping Label")

for i, label in enumerate(le.classes_):

    print(i, "=", label)

# =====================================================
# FITUR
# =====================================================

drop_cols = [
    "created_at",
    "dt",
    "status",
    "status_future",
    "target"
]

X = df.drop(columns=drop_cols)

y = df["target"]

print("\nJumlah Fitur:")
print(X.shape[1])

print("\nDaftar Fitur:")

for i, col in enumerate(X.columns, start=1):

    print(i, col)

# =====================================================
# SPLIT
# =====================================================

split_idx = int(
    len(df) * 0.8
)

X_train = X.iloc[:split_idx]
X_test = X.iloc[split_idx:]

y_train = y.iloc[:split_idx]
y_test = y.iloc[split_idx:]

# =====================================================
# SMOTE
# =====================================================

print("\nDistribusi Awal")

print(
    pd.Series(y_train)
    .value_counts()
)

min_class = min(
    Counter(y_train).values()
)

if min_class > 5:

    smote = SMOTE(
        random_state=42,
        k_neighbors=5
    )

    X_train_res, y_train_res = (
        smote.fit_resample(
            X_train,
            y_train
        )
    )

else:

    X_train_res = X_train
    y_train_res = y_train

print("\nDistribusi Setelah SMOTE")

print(
    pd.Series(y_train_res)
    .value_counts()
)

# =====================================================
# RANDOM FOREST
# =====================================================

rf = RandomForestClassifier(
    n_estimators=300,
    max_depth=15,
    min_samples_split=5,
    min_samples_leaf=2,
    class_weight="balanced",
    random_state=42,
    n_jobs=-1
)

rf.fit(
    X_train_res,
    y_train_res
)

# =====================================================
# SIMPAN MODEL
# =====================================================

joblib.dump(
    rf,
    "train_model/rf_cuaca_30menit.pkl"
)

joblib.dump(
    le,
    "train_model/label_encoder_30menit.pkl"
)

print("\nModel berhasil disimpan")

# =====================================================
# EVALUASI
# =====================================================

y_pred = rf.predict(
    X_test
)

acc = accuracy_score(
    y_test,
    y_pred
)

precision = precision_score(
    y_test,
    y_pred,
    average="macro"
)

recall = recall_score(
    y_test,
    y_pred,
    average="macro"
)

f1 = f1_score(
    y_test,
    y_pred,
    average="macro"
)

print("\nHASIL EVALUASI")

print("Accuracy :", acc)
print("Precision:", precision)
print("Recall   :", recall)
print("F1 Score :", f1)

print(
    classification_report(
        y_test,
        y_pred,
        target_names=le.classes_
    )
)

# =====================================================
# FEATURE IMPORTANCE
# =====================================================

importance = pd.DataFrame({

    "Feature": X.columns,
    "Importance": rf.feature_importances_

})

importance = importance.sort_values(
    by="Importance",
    ascending=False
)

print("\nTOP FEATURE")

print(
    importance.head(20)
)

importance.to_csv(
    "train_model/feature_importance.csv",
    index=False
)

# =====================================================
# TIME SERIES CV
# =====================================================

print("\nTIME SERIES CV")

tscv = TimeSeriesSplit(
    n_splits=5
)

scores = []

for fold, (tr, te) in enumerate(
    tscv.split(X),
    start=1
):

    model = RandomForestClassifier(
        n_estimators=300,
        max_depth=15,
        min_samples_split=5,
        min_samples_leaf=2,
        class_weight="balanced",
        random_state=42,
        n_jobs=-1
    )

    model.fit(
        X.iloc[tr],
        y.iloc[tr]
    )

    pred = model.predict(
        X.iloc[te]
    )

    score = accuracy_score(
        y.iloc[te],
        pred
    )

    scores.append(score)

    print(
        f"Fold {fold}: {score:.4f}"
    )

print("\nRata-rata CV:")

print(
    np.mean(scores)
)

print("\nSELESAI")