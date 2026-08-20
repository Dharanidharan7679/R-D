import pandas as pd

from xgboost import XGBRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score


DATASET_PATH = "dataset/stress_training_data.csv"

FEATURES = [
    "heart_rate",
    "spo2",
    "systolic_bp",
    "diastolic_bp",
    "hrv",
    "sleep_hours",
    "activity_steps",
    "calories",
]

TARGET = "stress"


print()
print("=" * 70)
print("FULL FEATURE STRESS MODEL TEST")
print("=" * 70)


df = pd.read_csv(DATASET_PATH)


print()
print("Original records:", len(df))


# ------------------------------------------------------------
# Convert columns to numeric
# ------------------------------------------------------------

for column in FEATURES + [TARGET]:

    df[column] = pd.to_numeric(
        df[column],
        errors="coerce"
    )


# ------------------------------------------------------------
# Remove missing values
# ------------------------------------------------------------

df = df.dropna(
    subset=FEATURES + [TARGET]
)


print(
    "Records after cleaning:",
    len(df)
)


# ------------------------------------------------------------
# Features and target
# ------------------------------------------------------------

X = df[FEATURES]

y = df[TARGET]


# ------------------------------------------------------------
# Train/test split
# ------------------------------------------------------------

X_train, X_test, y_train, y_test = train_test_split(

    X,
    y,

    test_size=0.20,

    random_state=42,
)


print()
print("Training records:", len(X_train))
print("Testing records :", len(X_test))


# ------------------------------------------------------------
# Train model
# ------------------------------------------------------------

print()
print("=" * 70)
print("TRAINING FULL FEATURE XGBOOST")
print("=" * 70)


model = XGBRegressor(

    n_estimators=400,

    max_depth=6,

    learning_rate=0.05,

    subsample=0.8,

    colsample_bytree=0.8,

    random_state=42,

    objective="reg:squarederror",

    tree_method="hist",
)


model.fit(
    X_train,
    y_train,
)


print()
print("Training completed.")


# ------------------------------------------------------------
# Prediction
# ------------------------------------------------------------

predictions = model.predict(
    X_test
)


# ------------------------------------------------------------
# Performance
# ------------------------------------------------------------

mae = mean_absolute_error(
    y_test,
    predictions
)


rmse = mean_squared_error(
    y_test,
    predictions
) ** 0.5


r2 = r2_score(
    y_test,
    predictions
)


print()
print("=" * 70)
print("FULL FEATURE MODEL PERFORMANCE")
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


# ------------------------------------------------------------
# Feature importance
# ------------------------------------------------------------

print()
print("=" * 70)
print("FEATURE IMPORTANCE")
print("=" * 70)


importance = pd.DataFrame({

    "feature": FEATURES,

    "importance":
        model.feature_importances_,

})


importance = importance.sort_values(
    "importance",
    ascending=False,
)


print(
    importance.to_string(
        index=False
    )
)


# ------------------------------------------------------------
# Sample predictions
# ------------------------------------------------------------

print()
print("=" * 70)
print("SAMPLE PREDICTIONS")
print("=" * 70)


results = pd.DataFrame({

    "actual_stress":
        y_test.head(10).values,

    "predicted_stress":
        predictions[:10],

})


print(
    results.to_string(
        index=False
    )
)


print()
print("=" * 70)
print("TEST COMPLETED")
print("=" * 70)
