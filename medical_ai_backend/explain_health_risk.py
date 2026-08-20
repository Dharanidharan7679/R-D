"""
EXPLAINABLE AI HEALTH RISK ENGINE
=================================

Reads the latest XGBoost + SHAP prediction produced by auto_predict.py
and converts the model output into human-readable explanations.

Firebase input:
users/<USER_ID>/ai_predictions  (latest prediction)

Firebase output:
users/<USER_ID>/explainable_ai/latest

IMPORTANT:
- SHAP explains how features influenced the model prediction.
- The health explanations below are contextual interpretations,
  NOT medical diagnoses.
- This script does NOT diagnose heart attack, stroke, or any disease.
"""

from datetime import datetime, timezone

from firebase_config import db


# ============================================================
# CONFIGURATION
# ============================================================

USER_ID = "6C:B3:61:9F:5C:41"


# ============================================================
# HELPERS
# ============================================================

def to_float(value):
    try:
        if value is None:
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def get_latest_prediction():
    """
    Read the newest AI prediction created by auto_predict.py.
    """

    query = (
        db.collection("users")
        .document(USER_ID)
        .collection("ai_predictions")
        .order_by(
            "prediction_timestamp",
            direction="DESCENDING",
        )
        .limit(1)
    )

    docs = list(query.stream())

    if not docs:
        return None

    document = docs[0]

    data = document.to_dict()
    data["_document_id"] = document.id

    return data


def feature_value(prediction, feature):
    """
    Read the feature from input_snapshot first.
    Fall back to the top-level prediction field.
    """

    snapshot = prediction.get(
        "input_snapshot",
        {},
    )

    if isinstance(snapshot, dict):
        value = snapshot.get(feature)

        if value is not None:
            return to_float(value)

    return to_float(
        prediction.get(feature)
    )


def shap_value(prediction, feature):
    shap_values = prediction.get(
        "shap_values",
        {},
    )

    if not isinstance(shap_values, dict):
        return 0.0

    return to_float(
        shap_values.get(feature)
    ) or 0.0


def direction_from_shap(value):
    if value > 0:
        return "increased_stress"

    if value < 0:
        return "reduced_stress"

    return "neutral"


# ============================================================
# HEALTH EXPLANATIONS
# ============================================================

def explain_heart_rate(value, shap):
    if value is None:
        return {
            "status": "NO_DATA",
            "model_effect": "No data available.",
            "health_interpretation": "Heart-rate data is unavailable.",
        }

    model_effect = (
        "Heart rate contributed positively to the model prediction."
        if shap >= 0 else
        "Heart rate contributed negatively to the model prediction."
    )

    if value >= 120:
        text = (
            "Heart rate is substantially elevated relative "
            "to the configured project reference. Elevated "
            "heart rate can occur with physical activity, "
            "stress, dehydration, illness, or other factors. "
            "The reading should be interpreted together with "
            "the user's activity and other measurements."
        )

    elif value >= 100:
        text = (
            "Heart rate is elevated relative to the configured "
            "project reference. This can occur with exercise, "
            "stress, dehydration, illness, or other factors."
        )

    else:
        text = (
            "Heart rate is not elevated according to the "
            "configured project reference."
        )

    return {
        "status": "INTERPRETATION",
        "model_effect": model_effect,
        "health_interpretation": text,
    }


def explain_systolic_bp(value, shap):
    if value is None:
        return {
            "status": "NO_DATA",
            "model_effect": "No data available.",
            "health_interpretation": "Systolic blood-pressure data is unavailable.",
        }

    model_effect = (
        "Systolic blood pressure contributed positively to the model prediction."
        if shap >= 0 else
        "Systolic blood pressure contributed negatively to the model prediction."
    )

    if value >= 180:
        text = (
            "Systolic blood pressure is in a very high range. "
            "This is a monitoring signal, not a diagnosis. "
            "If this reading is repeated and accompanied by "
            "concerning symptoms, urgent medical evaluation "
            "may be appropriate."
        )

    elif value >= 140:
        text = (
            "Systolic blood pressure is elevated relative to "
            "the configured project reference. Persistent "
            "elevation is an important cardiovascular risk "
            "factor and should be interpreted using repeated "
            "accurate measurements."
        )

    else:
        text = (
            "Systolic blood pressure is not elevated according "
            "to the configured project reference."
        )

    return {
        "status": "INTERPRETATION",
        "model_effect": model_effect,
        "health_interpretation": text,
    }


def explain_diastolic_bp(value, shap):
    if value is None:
        return {
            "status": "NO_DATA",
            "model_effect": "No data available.",
            "health_interpretation": "Diastolic blood-pressure data is unavailable.",
        }

    model_effect = (
        "Diastolic blood pressure contributed positively to the model prediction."
        if shap >= 0 else
        "Diastolic blood pressure contributed negatively to the model prediction."
    )

    if value >= 120:
        text = (
            "Diastolic blood pressure is in a very high range. "
            "This is a monitoring signal and not a diagnosis."
        )

    elif value >= 90:
        text = (
            "Diastolic blood pressure is elevated relative to "
            "the configured project reference. Persistent "
            "elevation should be assessed using repeated "
            "accurate measurements."
        )

    else:
        text = (
            "Diastolic blood pressure is not elevated according "
            "to the configured project reference."
        )

    return {
        "status": "INTERPRETATION",
        "model_effect": model_effect,
        "health_interpretation": text,
    }


def explain_activity(value, shap):
    if value is None:
        return {
            "status": "NO_DATA",
            "model_effect": "No data available.",
            "health_interpretation": "Activity data is unavailable.",
        }

    model_effect = (
        "Activity level contributed positively to the model prediction."
        if shap >= 0 else
        "Activity level contributed negatively to the model prediction."
    )

    if value < 1500:
        text = (
            "Recorded activity is relatively low for this "
            "measurement. Lower activity can contribute to "
            "the model's current health profile, but activity "
            "must be interpreted in the context of time of day "
            "and the user's normal routine."
        )

    elif value < 5000:
        text = (
            "Recorded activity is moderate for this measurement. "
            "Its contribution should be interpreted together with "
            "heart rate, blood pressure, and the user's baseline."
        )

    else:
        text = (
            "Recorded activity is relatively high for this "
            "measurement. Physical activity can itself raise "
            "heart rate temporarily, so the timing of measurements "
            "is important."
        )

    return {
        "status": "INTERPRETATION",
        "model_effect": model_effect,
        "health_interpretation": text,
    }


def explain_calories(value, shap):
    if value is None:
        return {
            "status": "NO_DATA",
            "model_effect": "No data available.",
            "health_interpretation": "Calorie data is unavailable.",
        }

    model_effect = (
        "Calories contributed positively to the model prediction."
        if shap >= 0 else
        "Calories contributed negatively to the model prediction."
    )

    return {
        "status": "INTERPRETATION",
        "model_effect": model_effect,
        "health_interpretation": (
            "Calories are an activity-related feature used by "
            "the current XGBoost model. Its meaning depends on "
            "the user's activity level and measurement period."
        ),
    }


EXPLANATION_FUNCTIONS = {
    "heart_rate": explain_heart_rate,
    "systolic_bp": explain_systolic_bp,
    "diastolic_bp": explain_diastolic_bp,
    "activity_steps": explain_activity,
    "calories": explain_calories,
}


DISPLAY_NAMES = {
    "heart_rate": "Heart Rate",
    "systolic_bp": "Systolic Blood Pressure",
    "diastolic_bp": "Diastolic Blood Pressure",
    "activity_steps": "Activity / Steps",
    "calories": "Calories",
}


# ============================================================
# BUILD XAI EXPLANATIONS
# ============================================================

def build_explanations(prediction):
    explanations = {}

    for feature, function in EXPLANATION_FUNCTIONS.items():

        value = feature_value(
            prediction,
            feature,
        )

        shap = shap_value(
            prediction,
            feature,
        )

        interpretation = function(
            value,
            shap,
        )

        explanations[feature] = {
            "display_name": DISPLAY_NAMES[feature],
            "value": value,
            "shap_contribution": round(
                shap,
                6,
            ),
            "absolute_shap_impact": round(
                abs(shap),
                6,
            ),
            "direction": direction_from_shap(
                shap
            ),
            "status": interpretation[
                "status"
            ],
            "model_effect": interpretation.get(
                "model_effect", ""
            ),
            "health_interpretation": interpretation.get(
                "health_interpretation", ""
            ),
            "baseline": "Baseline unavailable.",
        }

    return explanations


# ============================================================
# OVERALL EXPLANATION
# ============================================================

def build_overall_explanation(
    prediction,
    explanations,
):
    stress = to_float(
        prediction.get("predicted_stress")
    )

    level = str(
        prediction.get(
            "stress_level",
            "Unknown",
        )
    )

    usable = [
        item
        for item in explanations.values()
        if item["value"] is not None
    ]

    ranked = sorted(
        usable,
        key=lambda item:
        item["absolute_shap_impact"],
        reverse=True,
    )

    if not ranked:
        return (
            "The AI prediction was generated, but "
            "feature-level explanation data is unavailable."
        )

    top = ranked[:3]

    names = [
        item["display_name"]
        for item in top
    ]

    if stress is not None:
        score_text = (
            f"The model predicted a stress score "
            f"of {stress:.2f} ({level}).\n"
        )
    else:
        score_text = (
            f"The model predicted stress level "
            f"{level}.\n"
        )

    if len(names) == 1:
        feature_text = names[0]
    elif len(names) == 2:
        feature_text = f"{names[0]} and {names[1]}"
    else:
        feature_text = f"{names[0]}, {names[1]}, and {names[2]}"

    explanation_parts = [
        score_text,
        f"The strongest contributors to this prediction were {feature_text}.\n\n"
    ]

    for item in top:
        direction = "positively" if item["shap_contribution"] >= 0 else "negatively"
        explanation_parts.append(
            f"{item['display_name']} contributed {direction} to the prediction.\n"
        )

    explanation_parts.append(
        "\nThese explanations describe how the model arrived at its "
        "prediction and should not be interpreted as a medical diagnosis."
    )

    return "".join(explanation_parts)


# ============================================================
# CARDIOVASCULAR RISK SIGNAL
# ============================================================

def build_cardiovascular_signal(prediction):
    heart_rate = feature_value(
        prediction,
        "heart_rate",
    )

    systolic = feature_value(
        prediction,
        "systolic_bp",
    )

    diastolic = feature_value(
        prediction,
        "diastolic_bp",
    )

    signals = []

    if heart_rate is not None and heart_rate >= 100:
        signals.append(
            "elevated heart rate"
        )

    if systolic is not None and systolic >= 140:
        signals.append(
            "elevated systolic blood pressure"
        )

    if diastolic is not None and diastolic >= 90:
        signals.append(
            "elevated diastolic blood pressure"
        )

    if not signals:
        return {
            "status": "NO_ELEVATED_SIGNAL",
            "message": (
                "No elevated cardiovascular-related "
                "measurement was detected by the configured "
                "project rules."
            ),
            "signals": [],
        }

    return {
        "status": "MONITORING_SIGNAL",
        "message": (
            "Multiple cardiovascular-related measurements are elevated "
            "relative to the configured reference/baseline. This is a "
            "monitoring signal, not a medical diagnosis."
        ),
        "signals": signals,
    }


# ============================================================
# SAVE TO FIREBASE
# ============================================================

def save_xai_result(
    prediction,
    explanations,
    overall_explanation,
    cardiovascular_signal,
):
    result = {
        "device_id": USER_ID,

        "predicted_stress":
            prediction.get(
                "predicted_stress"
            ),

        "stress_level":
            prediction.get(
                "stress_level"
            ),

        "model":
            prediction.get(
                "model",
                "XGBoost",
            ),

        "model_version":
            prediction.get(
                "model_version",
                "live_5_feature",
            ),

        "explanation_method": "SHAP",

        "source_prediction_id":
            prediction.get(
                "_document_id"
            ),

        "prediction_timestamp":
            prediction.get(
                "prediction_timestamp"
            ),

        "input_snapshot":
            prediction.get(
                "input_snapshot",
                {},
            ),

        "shap_values":
            prediction.get(
                "shap_values",
                {},
            ),

        "top_contributing_features":
            prediction.get(
                "top_contributing_features",
                [],
            ),

        "explanations":
            explanations,

        "overall_explanation":
            overall_explanation,

        "cardiovascular_signal":
            cardiovascular_signal,

        "generated_at":
            datetime.now(
                timezone.utc
            ),

        "module":
            "explainable_ai_health_risk",

        "version":
            "v1",
    }

    (
        db.collection("users")
        .document(USER_ID)
        .collection("explainable_ai")
        .document("latest")
        .set(result)
    )

    return result


# ============================================================
# DISPLAY
# ============================================================

def print_result(
    prediction,
    explanations,
    overall_explanation,
    cardiovascular_signal,
):
    print()
    print("=" * 70)
    print("EXPLAINABLE AI HEALTH ANALYSIS")
    print("=" * 70)

    print()
    print(
        f"Model              : "
        f"{prediction.get('model', 'XGBoost')}"
    )

    print(
        "Explanation Method : SHAP"
    )

    print(
        f"Predicted Stress   : "
        f"{prediction.get('predicted_stress')}"
    )

    print(
        f"Stress Level       : "
        f"{prediction.get('stress_level')}"
    )

    print()
    print("WHY DID THE AI PREDICT THIS?")
    print("-" * 70)

    ranked = sorted(
        explanations.values(),
        key=lambda item:
        item["absolute_shap_impact"],
        reverse=True,
    )

    for index, item in enumerate(
        ranked,
        start=1,
    ):
        print()
        print(
            f"{index}. "
            f"{item['display_name']}"
        )

        print(
            f"   Value       : "
            f"{item['value']}"
        )

        print(
            f"   SHAP        : "
            f"{item['shap_contribution']:+.4f}"
        )

        print(
            f"   Direction   : "
            f"{item['direction']}"
        )

        print(
            f"   Model Effect: "
            f"{item.get('model_effect', '')}"
        )

        print(
            f"   Health Int. : "
            f"{item.get('health_interpretation', '')}"
        )

    print()
    print("=" * 70)
    print("OVERALL XAI EXPLANATION")
    print("=" * 70)

    print(
        overall_explanation
    )

    print()
    print("=" * 70)
    print("CARDIOVASCULAR MONITORING SIGNAL")
    print("=" * 70)

    print(
        f"Status : "
        f"{cardiovascular_signal['status']}"
    )

    print(
        cardiovascular_signal["message"]
    )

    if cardiovascular_signal[
        "signals"
    ]:
        print()
        print("Detected signals:")

        for signal in cardiovascular_signal[
            "signals"
        ]:
            print(
                f" - {signal}"
            )

    print()
    print(
        "NOTE: This system provides AI/model "
        "explanations and monitoring signals. "
        "It does not diagnose heart attack, "
        "stroke, or any other medical condition."
    )


# ============================================================
# MAIN
# ============================================================

def main():

    print()
    print("=" * 70)
    print("EXPLAINABLE AI ENGINE")
    print("=" * 70)

    print()
    print("Reading latest XGBoost prediction...")

    prediction = get_latest_prediction()

    if prediction is None:
        print()
        print(
            "No AI prediction found."
        )
        print(
            "Run auto_predict.py first and wait "
            "for a prediction."
        )
        return

    print(
        "Prediction found:",
        prediction.get(
            "_document_id"
        ),
    )

    explanations = build_explanations(
        prediction
    )

    overall_explanation = (
        build_overall_explanation(
            prediction,
            explanations,
        )
    )

    cardiovascular_signal = (
        build_cardiovascular_signal(
            prediction
        )
    )

    print_result(
        prediction,
        explanations,
        overall_explanation,
        cardiovascular_signal,
    )

    save_xai_result(
        prediction,
        explanations,
        overall_explanation,
        cardiovascular_signal,
    )

    print()
    print("=" * 70)
    print("EXPLAINABLE AI RESULT SAVED TO FIREBASE")
    print("=" * 70)

    print()
    print(
        "Path:"
    )

    print(
        f"users/{USER_ID}/"
        "explainable_ai/latest"
    )


if __name__ == "__main__":
    main()
