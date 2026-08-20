import pandas as pd
import joblib

from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

from xgboost import XGBRegressor


# --------------------------------------------------
# 1. Load training dataset
# --------------------------------------------------

FILE_PATH = "dataset/stress_training_data.csv"

df = pd.read_csv(FILE_PATH)


# --------------------------------------------------
# 2. Define features and target
# --------------------------------------------------

FEATURES = [
    "heart_rate",
    "spo2",
    "systolic_bp",
    "diastolic_bp",
    "hrv",
    "sleep_hours",
    "activity_steps",
    "calories"
]

TARGET = "stress"


X = df[FEATURES]
y = df[TARGET]


print("\nDATASET")
print("=" * 60)

print("Total records:", len(df))
print("Number of features:", len(FEATURES))


# --------------------------------------------------
# 3. Train-test split
# --------------------------------------------------

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.20,
    random_state=42
)


print("\nDATA SPLIT")
print("=" * 60)

print("Training records:", len(X_train))
print("Testing records:", len(X_test))


# --------------------------------------------------
# 4. Create XGBoost model
# --------------------------------------------------

model = XGBRegressor(
    n_estimators=300,
    max_depth=6,
    learning_rate=0.05,
    subsample=0.8,
    colsample_bytree=0.8,
    objective="reg:squarederror",
    random_state=42
)


# --------------------------------------------------
# 5. Train model
# --------------------------------------------------

print("\nTRAINING XGBOOST...")
print("=" * 60)

model.fit(X_train, y_train)

print("Training completed!")


# --------------------------------------------------
# 6. Make predictions
# --------------------------------------------------

y_pred = model.predict(X_test)


# --------------------------------------------------
# 7. Evaluate model
# --------------------------------------------------

mae = mean_absolute_error(y_test, y_pred)

mse = mean_squared_error(y_test, y_pred)

rmse = mse ** 0.5

r2 = r2_score(y_test, y_pred)


print("\nMODEL PERFORMANCE")
print("=" * 60)

print(f"MAE  : {mae:.4f}")
print(f"RMSE : {rmse:.4f}")
print(f"R²   : {r2:.4f}")


# --------------------------------------------------
# 8. Save trained model
# --------------------------------------------------

joblib.dump(
    model,
    "stress_xgboost_model.pkl"
)

print("\nMODEL SAVED")
print("=" * 60)

print("stress_xgboost_model.pkl")
