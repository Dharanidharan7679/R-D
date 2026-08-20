import pandas as pd
import joblib

from firebase_config import db


# ============================================================
# CONFIGURATION
# ============================================================

USER_ID = "6C:B3:61:9F:5C:41"

MODEL_PATH = "stress_xgboost_model_live.pkl"


# ============================================================
# FEATURES USED BY LIVE MODEL
# ============================================================

FEATURES = [
    "heart_rate",
    "systolic_bp",
    "diastolic_bp",
    "activity_steps",
    "calories",
]


# ============================================================
# LOAD MODEL
# ============================================================

print("\nMODEL LOADING")
print("=" * 70)

model = joblib.load(MODEL_PATH)

print("Model loaded successfully:")
print(MODEL_PATH)


# ============================================================
# READ FIREBASE DATA
# ============================================================

print("\nREADING FIREBASE DATA")
print("=" * 70)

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

    print("No health records found in Firebase.")
    raise SystemExit


df = pd.DataFrame(records)

print(
    "Total Firebase records:",
    len(df)
)


# ============================================================
# CHECK TIMESTAMP
# ============================================================

if "timestamp" not in df.columns:

    print("ERROR: timestamp field not found.")
    raise SystemExit


df["timestamp"] = pd.to_datetime(
    df["timestamp"],
    utc=True,
    errors="coerce",
)


# ============================================================
# SORT NEWEST FIRST
# ============================================================

df = df.sort_values(
    "timestamp",
    ascending=False
).reset_index(drop=True)


# ============================================================
# FIND NEWEST COMPLETE RECORD
# ============================================================

print("\nSEARCHING FOR COMPLETE LIVE RECORD")
print("=" * 70)


selected_record = None
selected_index = None


for index, row in df.iterrows():

    candidate = {

        "heart_rate": row.get(
            "heartRate"
        ),

        "systolic_bp": row.get(
            "systolicBP"
        ),

        "diastolic_bp": row.get(
            "diastolicBP"
        ),

        "activity_steps": row.get(
            "activity"
        ),

        "calories": row.get(
            "calories"
        ),

    }

    # Check all five required values

    complete = True

    for feature in FEATURES:

        value = candidate[feature]

        if value is None:

            complete = False
            break

        try:

            if pd.isna(value):

                complete = False
                break

        except:

            complete = False
            break

    if complete:

        selected_record = row
        selected_index = index

        break


# ============================================================
# STOP IF NO COMPLETE RECORD EXISTS
# ============================================================

if selected_record is None:

    print(
        "No Firebase record currently contains all "
        "5 required model inputs."
    )

    print("\nRequired fields:")
    print(FEATURES)

    print(
        "\nPrediction was NOT performed."
    )

    raise SystemExit


# ============================================================
# DISPLAY SELECTED RECORD
# ============================================================

print("\nCOMPLETE FIREBASE RECORD FOUND")
print("=" * 70)

print(
    "Record ID:",
    selected_record["record_id"]
)

print(
    "Timestamp:",
    selected_record["timestamp"]
)

print(
    "Records skipped before complete record:",
    selected_index
)


# ============================================================
# CREATE MODEL INPUT
# ============================================================

live_data = {

    "heart_rate": selected_record.get(
        "heartRate"
    ),

    "systolic_bp": selected_record.get(
        "systolicBP"
    ),

    "diastolic_bp": selected_record.get(
        "diastolicBP"
    ),

    "activity_steps": selected_record.get(
        "activity"
    ),

    "calories": selected_record.get(
        "calories"
    ),

}


model_input = pd.DataFrame(
    [live_data],
    columns=FEATURES,
)


# ============================================================
# CONVERT TO NUMERIC
# ============================================================

for feature in FEATURES:

    model_input[feature] = pd.to_numeric(
        model_input[feature],
        errors="coerce",
    )


# ============================================================
# DISPLAY MODEL INPUT
# ============================================================

print("\nMODEL INPUT")
print("=" * 70)

print(
    model_input.to_string(index=False)
)


# ============================================================
# CHECK MISSING VALUES
# ============================================================

missing = model_input.isna().sum()


print("\nMISSING MODEL INPUTS")
print("=" * 70)

print(
    missing.to_string()
)


if model_input.isna().any().any():

    print(
        "\nERROR: Required values are still missing."
    )

    print(
        "Prediction was NOT performed."
    )

    raise SystemExit


# ============================================================
# MAKE PREDICTION
# ============================================================

print("\nRUNNING XGBOOST PREDICTION")
print("=" * 70)


prediction = model.predict(
    model_input
)


predicted_stress = float(
    prediction[0]
)


# ============================================================
# LIMIT SCORE TO 0–100
# ============================================================

predicted_stress = max(
    0.0,
    min(
        100.0,
        predicted_stress,
    ),
)


# ============================================================
# STRESS LEVEL
# ============================================================

if predicted_stress < 30:

    stress_level = "Low"

elif predicted_stress < 60:

    stress_level = "Moderate"

else:

    stress_level = "High"


# ============================================================
# DISPLAY PREDICTION
# ============================================================

print("\nLIVE STRESS PREDICTION")
print("=" * 70)

print(
    f"Predicted stress score : {predicted_stress:.2f}"
)

print(
    f"Stress level           : {stress_level}"
)


# ============================================================
# COMPARE WITH WATCH STRESS
# ============================================================

watch_stress = selected_record.get(
    "stress"
)


if watch_stress is not None:

    try:

        if not pd.isna(watch_stress):

            watch_stress = float(
                watch_stress
            )

            difference = abs(
                watch_stress
                -
                predicted_stress
            )

            print("\nWATCH STRESS COMPARISON")
            print("=" * 70)

            print(
                f"Watch stress : {watch_stress:.2f}"
            )

            print(
                f"AI prediction: {predicted_stress:.2f}"
            )

            print(
                f"Difference   : {difference:.2f}"
            )

    except:

        pass


# ============================================================
# SAVE RESULT
# ============================================================

result = pd.DataFrame({

    "timestamp": [
        selected_record["timestamp"]
    ],

    "record_id": [
        selected_record["record_id"]
    ],

    "heart_rate": [
        live_data["heart_rate"]
    ],

    "systolic_bp": [
        live_data["systolic_bp"]
    ],

    "diastolic_bp": [
        live_data["diastolic_bp"]
    ],

    "activity_steps": [
        live_data["activity_steps"]
    ],

    "calories": [
        live_data["calories"]
    ],

    "predicted_stress": [
        predicted_stress
    ],

    "stress_level": [
        stress_level
    ],

})


result.to_csv(
    "live_stress_prediction.csv",
    index=False,
)


print("\nRESULT SAVED")
print("=" * 70)

print(
    "live_stress_prediction.csv"
)


print("\nLIVE PREDICTION COMPLETED")
print("=" * 70)