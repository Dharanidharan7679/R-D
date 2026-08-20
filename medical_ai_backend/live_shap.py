import pandas as pd
import joblib
import shap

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
# READ FIREBASE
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

    print("No Firebase records found.")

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
    ascending=False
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
        "No complete Firebase record found."
    )

    raise SystemExit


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


if predicted_stress < 30:

    stress_level = "Low"

elif predicted_stress < 60:

    stress_level = "Moderate"

else:

    stress_level = "High"


print("\nLIVE PREDICTION")
print("=" * 70)

print(
    f"Stress score : {predicted_stress:.2f}"
)

print(
    f"Stress level : {stress_level}"
)


# ============================================================
# SHAP EXPLAINER
# ============================================================

print("\nCALCULATING SHAP VALUES")
print("=" * 70)


explainer = shap.TreeExplainer(
    model
)


shap_values = explainer(
    X_live
)


# ============================================================
# EXTRACT SHAP VALUES
# ============================================================

values = shap_values.values[0]


shap_result = pd.DataFrame({

    "feature": FEATURES,

    "value": [
        X_live.iloc[0][feature]
        for feature in FEATURES
    ],

    "shap_value": values,

})


# Absolute contribution

shap_result["absolute_impact"] = (
    shap_result["shap_value"].abs()
)


shap_result = shap_result.sort_values(
    "absolute_impact",
    ascending=False,
).reset_index(drop=True)


# ============================================================
# DISPLAY SHAP RESULT
# ============================================================

print("\nLIVE SHAP FEATURE CONTRIBUTIONS")
print("=" * 70)

print(
    shap_result.to_string(
        index=False
    )
)


# ============================================================
# SAVE SHAP RESULT
# ============================================================

shap_result.to_csv(
    "live_shap_explanation.csv",
    index=False,
)


print("\nSHAP RESULT SAVED")
print("=" * 70)

print(
    "live_shap_explanation.csv"
)


# ============================================================
# TOP CONTRIBUTING FEATURES
# ============================================================

print("\nTOP CONTRIBUTING FEATURES")
print("=" * 70)


for i, row in shap_result.head(5).iterrows():

    direction = (
        "increased"
        if row["shap_value"] > 0
        else "decreased"
    )

    print(
        f"{i + 1}. {row['feature']} "
        f"({direction} stress, "
        f"SHAP = {row['shap_value']:.4f})"
    )


print("\nLIVE SHAP ANALYSIS COMPLETED")
print("=" * 70)
