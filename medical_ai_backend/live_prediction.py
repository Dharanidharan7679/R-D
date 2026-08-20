import pandas as pd
import joblib

from firebase_config import db


# --------------------------------------------------
# 1. User
# --------------------------------------------------

USER_ID = "6C:B3:61:9F:5C:41"


# --------------------------------------------------
# 2. Load trained model
# --------------------------------------------------

model = joblib.load("stress_xgboost_model.pkl")

print("\nMODEL LOADED")
print("=" * 60)


# --------------------------------------------------
# 3. Read Firebase health data
# --------------------------------------------------

docs = (
    db.collection("users")
    .document(USER_ID)
    .collection("health_data")
    .stream()
)


records = []

for doc in docs:

    data = doc.to_dict()

    data["record_id"] = doc.id

    records.append(data)


if not records:

    print("No health records found.")

    exit()


# --------------------------------------------------
# 4. Create DataFrame
# --------------------------------------------------

df = pd.DataFrame(records)


print("\nFIREBASE RECORDS")
print("=" * 60)

print("Total records:", len(df))


# --------------------------------------------------
# 5. Sort by timestamp
# --------------------------------------------------

df["timestamp"] = pd.to_datetime(
    df["timestamp"],
    utc=True
)

df = df.sort_values(
    "timestamp"
)


# --------------------------------------------------
# 6. Get latest record
# --------------------------------------------------

latest = df.iloc[-1]


print("\nLATEST FIREBASE RECORD")
print("=" * 60)

print(latest)


# --------------------------------------------------
# 7. Prepare model input
# --------------------------------------------------

input_data = pd.DataFrame([{

    "heart_rate": latest.get(
        "heartRate"
    ),

    "spo2": latest.get(
        "spo2"
    ),

    "systolic_bp": latest.get(
        "systolicBP"
    ),

    "diastolic_bp": latest.get(
        "diastolicBP"
    ),

    "hrv": latest.get(
        "hrv"
    ),

    "sleep_hours": latest.get(
        "sleepHours"
    ),

    "activity_steps": latest.get(
        "activity"
    ),

    "calories": latest.get(
        "calories"
    )

}])


print("\nMODEL INPUT")
print("=" * 60)

print(input_data)


# --------------------------------------------------
# 8. Check missing values
# --------------------------------------------------

print("\nMISSING MODEL INPUTS")
print("=" * 60)

print(input_data.isnull().sum())
