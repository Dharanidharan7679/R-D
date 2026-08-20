import pandas as pd
import joblib
from datetime import datetime, timezone

from firebase_config import db


# ============================================================
# CONFIGURATION
# ============================================================

USER_ID = "6C:B3:61:9F:5C:41"

MODEL_PATH = "stress_xgboost_model_live.pkl"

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

print("\nLOADING MODEL")
print("=" * 70)

model = joblib.load(MODEL_PATH)

print("Model loaded successfully.")


# ============================================================
# READ FIREBASE HEALTH DATA
# ============================================================

print("\nREADING FIREBASE HEALTH DATA")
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

    print("No health records found.")

    raise SystemExit


df = pd.DataFrame(records)


# ============================================================
# TIMESTAMP
# ============================================================

df["timestamp"] = pd.to_datetime(
    df["timestamp"],
    utc=True,
    errors="coerce",
)


df = df.sort_values(
    "timestamp",
    ascending=False,
).reset_index(drop=True)


# ============================================================
# FIND COMPLETE RECORD
# ============================================================

selected_record = None


for _, row in df.iterrows():

    live_data = {

        "heart_rate": row.get("heartRate"),

        "systolic_bp": row.get("systolicBP"),

        "diastolic_bp": row.get("diastolicBP"),

        "activity_steps": row.get("activity"),

        "calories": row.get("calories"),

    }

    complete = True

    for feature in FEATURES:

        value = live_data[feature]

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

        break


if selected_record is None:

    print(
        "No complete health record found."
    )

    raise SystemExit


# ============================================================
# MODEL INPUT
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


X_live = pd.DataFrame(
    [live_data],
    columns=FEATURES,
)


for feature in FEATURES:

    X_live[feature] = pd.to_numeric(
        X_live[feature],
        errors="coerce",
    )


# ============================================================
# PREDICTION
# ============================================================

prediction = model.predict(
    X_live
)


predicted_stress = float(
    prediction[0]
)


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
# SHAP
# ============================================================

import shap


explainer = shap.TreeExplainer(
    model
)


shap_values = explainer(
    X_live
)


values = shap_values.values[0]


# ============================================================
# CREATE SHAP DATA
# ============================================================

shap_data = {}


for feature, value in zip(
    FEATURES,
    values,
):

    shap_data[feature] = float(value)


# ============================================================
# TOP CONTRIBUTING FEATURES
# ============================================================

impact_data = []

for feature, value in zip(
    FEATURES,
    values,
):

    impact_data.append({

        "feature": feature,

        "shap_value": float(value),

        "absolute_impact": abs(
            float(value)
        ),

    })


impact_data = sorted(
    impact_data,
    key=lambda x: x["absolute_impact"],
    reverse=True,
)


# ============================================================
# TOP 3 FEATURES
# ============================================================

top_features = []

for item in impact_data[:3]:

    direction = (
        "increased"
        if item["shap_value"] > 0
        else "decreased"
    )

    top_features.append({

        "feature": item["feature"],

        "shap_value": item["shap_value"],

        "direction": direction,

    })


# ============================================================
# SAVE AI RESULT TO FIREBASE
# ============================================================

print("\nSAVING AI RESULT TO FIREBASE")
print("=" * 70)


result_data = {

    "prediction_type": "stress",

    "predicted_stress": predicted_stress,

    "stress_level": stress_level,

    "model": "XGBoost",

    "model_version": "live_5_feature",

    "source_health_record": selected_record[
        "record_id"
    ],

    "heart_rate": float(
        live_data["heart_rate"]
    ),

    "systolic_bp": float(
        live_data["systolic_bp"]
    ),

    "diastolic_bp": float(
        live_data["diastolic_bp"]
    ),

    "activity_steps": float(
        live_data["activity_steps"]
    ),

    "calories": float(
        live_data["calories"]
    ),

    "shap_values": shap_data,

    "top_contributing_features": top_features,

    "timestamp": datetime.now(
        timezone.utc
    ),

}


db.collection(
    "users"
).document(
    USER_ID
).collection(
    "ai_predictions"
).add(
    result_data
)


print("AI result saved successfully!")


# ============================================================
# DISPLAY RESULT
# ============================================================

print("\nAI RESULT")
print("=" * 70)

print(
    f"Predicted stress : {predicted_stress:.2f}"
)

print(
    f"Stress level     : {stress_level}"
)

print("\nTOP FEATURES")
print("=" * 70)

for item in top_features:

    print(
        f"{item['feature']} : "
        f"{item['direction']} stress "
        f"({item['shap_value']:.4f})"
    )


print("\nDONE")
print("=" * 70)
