import time
from datetime import datetime, timezone

import pandas as pd
import joblib
import shap

from firebase_config import db


# ============================================================
# CONFIGURATION
# ============================================================

USER_ID = "6C:B3:61:9F:5C:41"

import os
base_dir = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(base_dir, "stress_xgboost_model_live.pkl")

# Minimum time between AI predictions
PREDICTION_INTERVAL = 30

# Maximum age allowed for any input used in a live prediction.
# 30 minutes = 1800 seconds.
#
# If your smartwatch sends activity/calorie data less frequently,
# increase this value to 3600 (1 hour) or another suitable value.
MAX_INPUT_AGE_SECONDS = 30 * 60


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

print()
print("=" * 70)
print("AUTOMATIC AI STRESS PREDICTION")
print("=" * 70)

print()
print("Loading XGBoost model...")

model = joblib.load(MODEL_PATH)

print("Model loaded successfully.")


# ============================================================
# VARIABLES
# ============================================================

latest_values = {
    "heart_rate": None,
    "systolic_bp": None,
    "diastolic_bp": None,
    "activity_steps": None,
    "calories": None,
}


latest_record_ids = {}

# Timestamp of the Firebase health_data document that supplied each feature.
# This lets us see exactly which measurement was used for each AI input.
latest_record_timestamps = {}

last_prediction_time = 0


# ============================================================
# FIREBASE TIMESTAMP HELPER
# ============================================================

def normalize_timestamp(value):
    """
    Convert a Firestore/Python timestamp to an ISO-8601 string.
    Keeps the original value readable in Firebase.
    """
    if value is None:
        return None

    if isinstance(value, datetime):
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc).isoformat()

    return str(value)


# ============================================================
# TIMESTAMP COMPARISON
# ============================================================

def timestamp_for_compare(value):
    if value is None:
        return None

    if isinstance(value, datetime):
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)

    if hasattr(value, "to_datetime"):
        value = value.to_datetime()
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)

    try:
        value = datetime.fromisoformat(
            str(value).replace("Z", "+00:00")
        )
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)
    except Exception:
        return None


def should_replace_feature(feature, incoming_timestamp):
    # The listener's initial snapshot can contain old documents.
    # Only keep a value when its Firebase timestamp is newer.
    incoming = timestamp_for_compare(incoming_timestamp)
    existing = timestamp_for_compare(
        latest_record_timestamps.get(feature)
    )

    if existing is None:
        return True

    if incoming is None:
        return False

    return incoming >= existing


# ============================================================
# UPDATE LATEST VALUE
# ============================================================

def update_from_record(data, record_id):

    changed = False

    # Timestamp belonging to this Firebase health_data document.
    source_timestamp = normalize_timestamp(data.get("timestamp"))

    # --------------------------------------------------------
    # Heart rate
    # --------------------------------------------------------

    if (
        data.get("heartRate") is not None
        and should_replace_feature(
            "heart_rate",
            source_timestamp,
        )
    ):
        latest_values["heart_rate"] = data[
            "heartRate"
        ]

        latest_record_ids[
            "heart_rate"
        ] = record_id

        latest_record_timestamps[
            "heart_rate"
        ] = source_timestamp

        changed = True


    # --------------------------------------------------------
    # Systolic BP
    # --------------------------------------------------------

    if (
        data.get("systolicBP") is not None
        and should_replace_feature(
            "systolic_bp",
            source_timestamp,
        )
    ):
        latest_values["systolic_bp"] = data[
            "systolicBP"
        ]

        latest_record_ids[
            "systolic_bp"
        ] = record_id

        latest_record_timestamps[
            "systolic_bp"
        ] = source_timestamp

        changed = True


    # --------------------------------------------------------
    # Diastolic BP
    # --------------------------------------------------------

    if (
        data.get("diastolicBP") is not None
        and should_replace_feature(
            "diastolic_bp",
            source_timestamp,
        )
    ):
        latest_values["diastolic_bp"] = data[
            "diastolicBP"
        ]

        latest_record_ids[
            "diastolic_bp"
        ] = record_id

        latest_record_timestamps[
            "diastolic_bp"
        ] = source_timestamp

        changed = True


    # --------------------------------------------------------
    # Activity / Steps
    # --------------------------------------------------------

    if (
        data.get("activity") is not None
        and should_replace_feature(
            "activity_steps",
            source_timestamp,
        )
    ):
        latest_values["activity_steps"] = data[
            "activity"
        ]

        latest_record_ids[
            "activity_steps"
        ] = record_id

        latest_record_timestamps[
            "activity_steps"
        ] = source_timestamp

        changed = True


    # --------------------------------------------------------
    # Calories
    # --------------------------------------------------------

    if (
        data.get("calories") is not None
        and should_replace_feature(
            "calories",
            source_timestamp,
        )
    ):
        latest_values["calories"] = data[
            "calories"
        ]

        latest_record_ids[
            "calories"
        ] = record_id

        latest_record_timestamps[
            "calories"
        ] = source_timestamp

        changed = True


    return changed


# ============================================================
# CHECK WHETHER ALL MODEL INPUTS EXIST
# ============================================================

def inputs_available():

    for feature in FEATURES:

        if latest_values[feature] is None:

            return False

    return True


# ============================================================
# CHECK INPUT FRESHNESS
# ============================================================

def check_input_freshness():
    """
    Make sure every feature used by the AI is recent enough.

    Returns:
        (True, {}) when all five inputs are fresh.
        (False, stale_info) when one or more inputs are too old.
    """

    now = datetime.now(timezone.utc)
    stale_info = {}

    for feature in FEATURES:

        timestamp_value = latest_record_timestamps.get(
            feature
        )

        if timestamp_value is None:
            stale_info[feature] = "timestamp missing"
            continue

        source_time = timestamp_for_compare(
            timestamp_value
        )

        if source_time is None:
            stale_info[feature] = "invalid timestamp"
            continue

        age_seconds = (
            now - source_time
        ).total_seconds()

        # Future timestamps are treated as fresh.
        age_seconds = max(
            0,
            age_seconds,
        )

        if age_seconds > MAX_INPUT_AGE_SECONDS:

            stale_info[feature] = (
                f"{age_seconds / 60:.1f} minutes old"
            )

    return (
        len(stale_info) == 0,
        stale_info,
    )


# ============================================================
# MAKE AI PREDICTION
# ============================================================

def make_prediction():

    global last_prediction_time

    # --------------------------------------------------------
    # Prevent frequent predictions
    # --------------------------------------------------------

    current_time = time.time()

    if (
        current_time - last_prediction_time
        < PREDICTION_INTERVAL
    ):

        return


    # --------------------------------------------------------
    # Check inputs
    # --------------------------------------------------------

    if not inputs_available():

        print()
        print("Waiting for all required AI inputs...")

        missing = []

        for feature in FEATURES:

            if latest_values[feature] is None:

                missing.append(feature)


        print(
            "Missing:",
            ", ".join(missing)
        )

        return


    # --------------------------------------------------------
    # Check input freshness
    # --------------------------------------------------------

    inputs_fresh, stale_inputs = (
        check_input_freshness()
    )

    if not inputs_fresh:

        print()
        print("=" * 70)
        print("AI PREDICTION WAITING - STALE INPUT DATA")
        print("=" * 70)

        print(
            f"Maximum allowed input age: "
            f"{MAX_INPUT_AGE_SECONDS / 60:.0f} minutes"
        )

        for feature, reason in stale_inputs.items():

            print(
                f"{feature}: {reason}"
            )

        print()
        print(
            "Waiting for newer smartwatch measurements..."
        )

        return


    # --------------------------------------------------------
    # Create model input
    # --------------------------------------------------------

    X_live = pd.DataFrame(
        [[
            latest_values["heart_rate"],
            latest_values["systolic_bp"],
            latest_values["diastolic_bp"],
            latest_values["activity_steps"],
            latest_values["calories"],
        ]],
        columns=FEATURES,
    )


    # --------------------------------------------------------
    # Convert to numeric
    # --------------------------------------------------------

    for feature in FEATURES:

        X_live[feature] = pd.to_numeric(
            X_live[feature],
            errors="coerce",
        )


    # --------------------------------------------------------
    # Validate
    # --------------------------------------------------------

    if X_live.isnull().any().any():

        print()
        print("Invalid AI input values.")

        return


    # ========================================================
    # XGBOOST PREDICTION
    # ========================================================

    prediction = model.predict(
        X_live
    )


    predicted_stress = float(
        prediction[0]
    )


    # Keep score between 0 and 100

    predicted_stress = max(
        0.0,
        min(
            100.0,
            predicted_stress,
        ),
    )


    # ========================================================
    # STRESS LEVEL
    # ========================================================

    # ========================================================
    # PROJECT STRESS LEVEL
    #
    # Project-specific 0-100 interpretation:
    #   0-49.99  -> Low
    #   50-79.99 -> Moderate
    #   80-100   -> High
    #
    # NOTE:
    # These are project classification thresholds for the
    # XGBoost 0-100 score. They are NOT clinical/medical
    # diagnostic cutoffs.
    # ========================================================

    if predicted_stress < 50:

        stress_level = "Low"

    elif predicted_stress < 80:

        stress_level = "Moderate"

    else:

        stress_level = "High"


    # ========================================================
    # SHAP
    # ========================================================

    print()
    print("Calculating SHAP explanation...")


    explainer = shap.TreeExplainer(
        model
    )


    shap_result = explainer(
        X_live
    )


    shap_values = shap_result.values[0]


    # ========================================================
    # SHAP DATA
    # ========================================================

    shap_data = {}

    feature_impacts = []


    for feature, value in zip(
        FEATURES,
        shap_values,
    ):

        value = float(value)


        shap_data[feature] = value


        feature_impacts.append({

            "feature": feature,

            "shap_value": value,

            "absolute_impact": abs(
                value
            ),

        })


    # --------------------------------------------------------
    # Sort by importance
    # --------------------------------------------------------

    feature_impacts.sort(
        key=lambda item:
        item["absolute_impact"],
        reverse=True,
    )


    # ========================================================
    # TOP 3 FEATURES
    # ========================================================

    top_features = []


    for item in feature_impacts[:3]:

        direction = (
            "increased"
            if item["shap_value"] > 0
            else "decreased"
        )


        top_features.append({

            "feature":
                item["feature"],

            "shap_value":
                item["shap_value"],

            "direction":
                direction,

        })


    # ========================================================
    # DISPLAY RESULT
    # ========================================================

    print()
    print("=" * 70)
    print("NEW AI PREDICTION")
    print("=" * 70)


    print(
        f"Heart Rate     : "
        f"{latest_values['heart_rate']}"
    )


    print(
        f"Systolic BP    : "
        f"{latest_values['systolic_bp']}"
    )


    print(
        f"Diastolic BP   : "
        f"{latest_values['diastolic_bp']}"
    )


    print(
        f"Activity Steps : "
        f"{latest_values['activity_steps']}"
    )


    print(
        f"Calories       : "
        f"{latest_values['calories']}"
    )


    print()
    print("AI RESULT")
    print("-" * 70)


    print(
        f"Predicted Stress : "
        f"{predicted_stress:.2f}"
    )


    print(
        f"Stress Level     : "
        f"{stress_level}"
    )


    print()
    print("TOP AI FEATURES")
    print("-" * 70)


    for item in top_features:

        print(
            f"{item['feature']} : "
            f"{item['direction']} stress "
            f"({item['shap_value']:.4f})"
        )


    # ========================================================
    # SAVE TO FIREBASE
    # ========================================================

    prediction_timestamp = datetime.now(timezone.utc)

    # Keep both the AI generation time and the source measurement
    # timestamps. This is important because the five model inputs
    # can arrive in separate Firebase health_data records.
    result_data = {

        "prediction_type":
            "stress",

        "predicted_stress":
            predicted_stress,

        "stress_level":
            stress_level,

        "model":
            "XGBoost",

        "model_version":
            "live_5_feature",

        "heart_rate":
            float(
                latest_values["heart_rate"]
            ),

        "systolic_bp":
            float(
                latest_values["systolic_bp"]
            ),

        "diastolic_bp":
            float(
                latest_values["diastolic_bp"]
            ),

        "activity_steps":
            float(
                latest_values["activity_steps"]
            ),

        "calories":
            float(
                latest_values["calories"]
            ),

        "shap_values":
            shap_data,

        "top_contributing_features":
            top_features,

        "source_records":
            latest_record_ids,

        "source_record_timestamps":
            latest_record_timestamps,

        # Time when this AI prediction was generated.
        "prediction_timestamp":
            prediction_timestamp,

        # Keep the existing timestamp field for compatibility.
        "timestamp":
            prediction_timestamp,

        # Exact values sent to XGBoost for this prediction.
        "input_snapshot": {
            "heart_rate":
                float(latest_values["heart_rate"]),
            "systolic_bp":
                float(latest_values["systolic_bp"]),
            "diastolic_bp":
                float(latest_values["diastolic_bp"]),
            "activity_steps":
                float(latest_values["activity_steps"]),
            "calories":
                float(latest_values["calories"]),
        },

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


    last_prediction_time = time.time()


    print()
    print("AI RESULT SAVED TO FIREBASE")
    print("=" * 70)

    print()
    print("PREDICTION TIMESTAMP (UTC):")
    print(prediction_timestamp.isoformat())

    print()
    print("SOURCE RECORDS USED (NEWEST PER FEATURE):")

    now = datetime.now(timezone.utc)

    for feature in FEATURES:

        source_time = timestamp_for_compare(
            latest_record_timestamps.get(feature)
        )

        age_minutes = 0.0

        if source_time is not None:

            age_minutes = max(
                0.0,
                (
                    now - source_time
                ).total_seconds() / 60.0,
            )

        print(
            f"{feature}: "
            f"record={latest_record_ids.get(feature)}, "
            f"time={latest_record_timestamps.get(feature)}, "
            f"age={age_minutes:.1f} min"
        )


# ============================================================
# FIREBASE LISTENER
# ============================================================

def on_health_data_change(
    collection_snapshot,
    changes,
    read_time,
):

    # --------------------------------------------------------
    # Only process changed documents
    # --------------------------------------------------------

    for change in changes:

        if change.type.name in [
            "ADDED",
            "MODIFIED",
        ]:

            document = change.document

            data = document.to_dict()

            update_from_record(
                data,
                document.id,
            )


    # --------------------------------------------------------
    # Try prediction
    # --------------------------------------------------------

    try:

        make_prediction()

    except Exception as e:

        print()
        print("Prediction error:")
        print(e)


# ============================================================
# START FIREBASE LISTENER
# ============================================================

print()
print("Starting Firebase listener...")


health_collection = (
    db.collection("users")
    .document(USER_ID)
    .collection("health_data")
)


watch = health_collection.on_snapshot(
    on_health_data_change
)


print()
print("=" * 70)
print("AUTOMATIC AI SYSTEM RUNNING")
print("=" * 70)

print()
print(
    "AI prediction interval:",
    PREDICTION_INTERVAL,
    "seconds"
)

print(
    "Maximum input age:",
    f"{MAX_INPUT_AGE_SECONDS / 60:.0f}",
    "minutes"
)

print()
print(
    "Waiting for smartwatch data..."
)

print(
    "Press CTRL + C to stop."
)


# ============================================================
# KEEP PROGRAM RUNNING
# ============================================================

try:

    while True:

        time.sleep(1)

except KeyboardInterrupt:

    print()
    print(
        "Automatic AI system stopped."
    )