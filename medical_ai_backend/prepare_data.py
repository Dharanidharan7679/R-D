import pandas as pd
from firebase_config import db


# ============================================================
# FIREBASE USER
# ============================================================

USER_ID = "6C:B3:61:9F:5C:41"


# ============================================================
# FEATURES REQUIRED BY THE NEW MODEL
# SpO2 is intentionally removed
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
# LOAD HEALTH DATA FROM FIREBASE
# ============================================================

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

    if not records:
        return pd.DataFrame()

    return pd.DataFrame(records)


# ============================================================
# LOAD DATA
# ============================================================

df = load_health_data()


# ============================================================
# CHECK EMPTY DATA
# ============================================================

if df.empty:

    print("\nNo health data found in Firebase.")

    raise SystemExit


# ============================================================
# RAW DATA
# ============================================================

print("\nRAW FIREBASE DATA")
print("=" * 70)

print(df.to_string(index=False))


# ============================================================
# DATA TYPES
# ============================================================

print("\nDATA TYPES")
print("=" * 70)

print(df.dtypes)


# ============================================================
# TIMESTAMP CONVERSION
# ============================================================

if "timestamp" in df.columns:

    df["timestamp"] = pd.to_datetime(
        df["timestamp"],
        utc=True,
        errors="coerce",
    )

else:

    print("\nWARNING: timestamp column not found.")


# ============================================================
# SORT BY TIME
# ============================================================

if "timestamp" in df.columns:

    df = df.sort_values(
        "timestamp"
    )


# ============================================================
# RENAME FIREBASE FIELDS TO MODEL NAMES
# ============================================================

rename_columns = {

    "heartRate": "heart_rate",

    "systolicBP": "systolic_bp",

    "diastolicBP": "diastolic_bp",

    "activity": "activity_steps",

    "sleepHours": "sleep_hours",

}


df = df.rename(
    columns=rename_columns
)


# ============================================================
# CONVERT NUMERIC HEALTH VALUES
# ============================================================

numeric_columns = [

    "heart_rate",
    "systolic_bp",
    "diastolic_bp",
    "hrv",
    "sleep_hours",
    "activity_steps",
    "calories",
    "stress",

]


for column in numeric_columns:

    if column in df.columns:

        df[column] = pd.to_numeric(
            df[column],
            errors="coerce",
        )


# ============================================================
# DISPLAY SORTED DATA
# ============================================================

print("\nSORTED FIREBASE DATA")
print("=" * 70)

print(
    df.to_string(index=False)
)


print(
    "\nNUMBER OF FIREBASE RECORDS:",
    len(df)
)


# ============================================================
# CHECK REQUIRED FEATURES
# ============================================================

print("\nREQUIRED MODEL FEATURES")
print("=" * 70)

for feature in FEATURES:

    if feature in df.columns:

        print(
            f"{feature:<20} AVAILABLE"
        )

    else:

        print(
            f"{feature:<20} MISSING"
        )


# ============================================================
# MISSING VALUES
# ============================================================

print("\nMISSING VALUES")
print("=" * 70)

for feature in FEATURES:

    if feature in df.columns:

        missing = df[feature].isna().sum()

        print(
            f"{feature:<20} {missing}"
        )

    else:

        print(
            f"{feature:<20} COLUMN NOT FOUND"
        )


# ============================================================
# CURRENT LIVE DATASET
# ============================================================

available_features = [

    feature

    for feature in FEATURES

    if feature in df.columns

]


print("\nAVAILABLE FEATURES FOR LIVE DATA")
print("=" * 70)

print(
    available_features
)


# ============================================================
# FINAL MODEL DATA
# ============================================================

model_columns = [

    "timestamp",
    "record_id",
]

model_columns += available_features


if TARGET in df.columns:

    model_columns.append(TARGET)


model_df = df[
    [
        column
        for column in model_columns
        if column in df.columns
    ]
].copy()


# ============================================================
# DISPLAY MODEL DATA
# ============================================================

print("\nMODEL DATA")
print("=" * 70)

print(
    model_df.to_string(index=False)
)


# ============================================================
# SAVE LIVE PREPARED DATA
# ============================================================

output_file = "dataset/live_health_data.csv"

model_df.to_csv(
    output_file,
    index=False,
)


print("\nLIVE DATA SAVED")
print("=" * 70)

print(
    output_file
)