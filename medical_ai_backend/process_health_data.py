import pandas as pd
import numpy as np
from firebase_config import db


USER_ID = "6C:B3:61:9F:5C:41"


def load_health_data():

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

    return pd.DataFrame(records)


# --------------------------------------------------
# 1. Load Firebase data
# --------------------------------------------------

df = load_health_data()

print("\nRAW RECORDS")
print("=" * 60)

print("Number of records:", len(df))


# --------------------------------------------------
# 2. Convert timestamp
# --------------------------------------------------

df["timestamp"] = pd.to_datetime(
    df["timestamp"],
    utc=True
)


# --------------------------------------------------
# 3. Sort by timestamp
# --------------------------------------------------

df = df.sort_values("timestamp")


# --------------------------------------------------
# 4. Create 1-minute time window
# --------------------------------------------------

df["time_window"] = df["timestamp"].dt.floor("1min")


# --------------------------------------------------
# 5. Combine currently available sensor readings
# --------------------------------------------------

processed = (
    df.groupby("time_window")
      .agg(
          heartRate=("heartRate", "mean"),
          stress=("stress", "last"),
          activity=("activity", "last")
      )
      .reset_index()
)


# --------------------------------------------------
# 6. Add future health parameters
# --------------------------------------------------

future_columns = [
    "spo2",
    "bloodPressure",
    "hrv",
    "sleep",
    "calories"
]

for column in future_columns:
    processed[column] = np.nan


# --------------------------------------------------
# 7. Arrange columns
# --------------------------------------------------

processed = processed[
    [
        "time_window",
        "heartRate",
        "spo2",
        "bloodPressure",
        "hrv",
        "sleep",
        "stress",
        "activity",
        "calories"
    ]
]


# --------------------------------------------------
# 8. Display processed data
# --------------------------------------------------

print("\nPROCESSED HEALTH DATA")
print("=" * 80)

print(processed.to_string(index=False))


# --------------------------------------------------
# 9. Check missing values
# --------------------------------------------------

print("\nMISSING VALUES")
print("=" * 80)

print(processed.isnull().sum())


# --------------------------------------------------
# 10. Save processed dataset
# --------------------------------------------------

processed.to_csv(
    "processed_health_data.csv",
    index=False
)

print("\nProcessed dataset saved successfully:")
print("processed_health_data.csv")