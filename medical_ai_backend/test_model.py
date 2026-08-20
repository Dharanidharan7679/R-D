import joblib
import pandas as pd

MODEL_PATH = "stress_xgboost_model_live.pkl"

model = joblib.load(MODEL_PATH)

features = [
    "heart_rate",
    "systolic_bp",
    "diastolic_bp",
    "activity_steps",
    "calories",
]


test_data = pd.DataFrame([
    [60, 110, 70, 5000, 1800],
    [65, 115, 75, 6000, 1900],
    [70, 120, 80, 7000, 2000],
    [75, 125, 82, 8000, 2200],
    [80, 130, 85, 9000, 2300],
    [85, 135, 90, 10000, 2400],
    [90, 140, 95, 12000, 2500],
    [95, 145, 100, 15000, 2700],
    [100, 150, 105, 20000, 3000],
    [110, 160, 110, 25000, 3200],
], columns=features)


predictions = model.predict(test_data)


print()
print("=" * 70)
print("MODEL TEST")
print("=" * 70)

for i, prediction in enumerate(predictions):

    prediction = float(prediction)

    prediction = max(
        0,
        min(100, prediction)
    )

    if prediction < 30:
        level = "Low"

    elif prediction < 60:
        level = "Moderate"

    else:
        level = "High"

    print(
        f"Test {i + 1}: "
        f"Stress = {prediction:.2f} "
        f"-> {level}"
    )
