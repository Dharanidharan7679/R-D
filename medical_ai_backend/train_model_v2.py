import pandas as pd
import numpy as np
import joblib

from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score,
)

from xgboost import XGBRegressor


# ============================================================
# FILES
# ============================================================

DATASET_PATH = "dataset/stress_training_data.csv"

MODEL_PATH = "stress_xgboost_model_v2.pkl"


# ============================================================
# FEATURES
# SpO2 intentionally removed
# ============================================================

FEATURES = [
    "heart_rate",
    "systolic_bp",
    "diastolic_bp",
    "hrv",
    "sleep_hours",
    "activity_steps",
    "calories",
]


TARGET = "stress"


# ============================================================
# LOAD DATASET
# ============================================================

print("\nLOADING DATASET")
print("=" * 70)

df = pd.read_csv(DATASET_PATH)

print("Total records:", len(df))


# ============================================================
# CHECK REQUIRED COLUMNS
# ============================================================

required_columns = FEATURES + [TARGET]

missing_columns = [
    column
    for column in required_columns
    if column not in df.columns
]


if missing_columns:

    print("\nERROR: Missing columns")
    print(missing_columns)

    raise SystemExit


print("\nRequired columns found successfully.")


# ============================================================
# SELECT FEATURES AND TARGET
# ============================================================

X = df[FEATURES].copy()

y = df[TARGET].copy()


# ============================================================
# CONVERT TO NUMERIC
# ============================================================

for column in FEATURES:

    X[column] = pd.to_numeric(
        X[column],
        errors="coerce",
    )


y = pd.to_numeric(
    y,
    errors="coerce",
)


# ============================================================
# REMOVE INVALID ROWS
# ============================================================

before = len(X)


valid_rows = (
    X.notna().all(axis=1)
    &
    y.notna()
)


X = X.loc[valid_rows].reset_index(drop=True)

y = y.loc[valid_rows].reset_index(drop=True)


after = len(X)


print("\nDATA CLEANING")
print("=" * 70)

print("Rows before cleaning:", before)

print("Rows after cleaning :", after)

print("Rows removed        :", before - after)


# ============================================================
# DISPLAY FEATURES
# ============================================================

print("\nMODEL FEATURES")
print("=" * 70)

for feature in FEATURES:

    print(feature)


print("\nTARGET")
print("=" * 70)

print(TARGET)


# ============================================================
# TRAIN / TEST SPLIT
# ============================================================

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.20,
    random_state=42,
)


print("\nDATA SPLIT")
print("=" * 70)

print("Training records:", len(X_train))

print("Testing records :", len(X_test))


# ============================================================
# CREATE XGBOOST MODEL
# ============================================================

print("\nTRAINING XGBOOST")
print("=" * 70)


model = XGBRegressor(
    n_estimators=300,
    max_depth=6,
    learning_rate=0.05,
    subsample=0.8,
    colsample_bytree=0.8,
    objective="reg:squarederror",
    random_state=42,
    n_jobs=-1,
)


# ============================================================
# TRAIN
# ============================================================

model.fit(
    X_train,
    y_train,
)


print("Training completed!")


# ============================================================
# PREDICTION
# ============================================================

y_pred = model.predict(
    X_test
)


# ============================================================
# PERFORMANCE
# ============================================================

mae = mean_absolute_error(
    y_test,
    y_pred,
)

rmse = np.sqrt(
    mean_squared_error(
        y_test,
        y_pred,
    )
)

r2 = r2_score(
    y_test,
    y_pred,
)


print("\nMODEL PERFORMANCE")
print("=" * 70)

print(
    f"MAE  : {mae:.4f}"
)

print(
    f"RMSE : {rmse:.4f}"
)

print(
    f"R2   : {r2:.4f}"
)


# ============================================================
# SAVE MODEL
# ============================================================

joblib.dump(
    model,
    MODEL_PATH,
)


print("\nMODEL SAVED")
print("=" * 70)

print(
    MODEL_PATH
)


# ============================================================
# SAVE FEATURE INFORMATION
# ============================================================

feature_info = {
    "features": FEATURES,
    "target": TARGET,
    "model": "XGBoost Regressor",
}


joblib.dump(
    feature_info,
    "stress_xgboost_features_v2.pkl",
)


print("\nFEATURE INFORMATION SAVED")
print("=" * 70)

print(
    "stress_xgboost_features_v2.pkl"
)


# ============================================================
# SAMPLE PREDICTIONS
# ============================================================

results = pd.DataFrame({

    "actual_stress": y_test.values,

    "predicted_stress": y_pred,

})


print("\nSAMPLE PREDICTIONS")
print("=" * 70)

print(
    results.head(10)
)
