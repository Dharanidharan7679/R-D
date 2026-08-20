import pandas as pd
from datetime import datetime, timezone

from firebase_config import db


# ============================================================
# CONFIGURATION
# ============================================================

USER_ID = "6C:B3:61:9F:5C:41"


# ============================================================
# STRESS LEVEL
# ============================================================

def get_stress_level(score):

    if score is None:
        return "Unknown"

    if score >= 80:
        return "High"

    elif score >= 60:
        return "Moderate"

    else:
        return "Low"


# ============================================================
# LOAD HEALTH TREND
# ============================================================

def load_health_trend():

    print()
    print("READING HEALTH TREND")
    print("=" * 70)

    doc = (
        db.collection("users")
        .document(USER_ID)
        .collection("health_trends")
        .document("latest")
        .get()
    )

    if not doc.exists:

        print("Health trend document not found.")

        return None

    return doc.to_dict()


# ============================================================
# LOAD LATEST AI PREDICTION
# ============================================================

def load_latest_ai_prediction():

    print()
    print("READING AI PREDICTION")
    print("=" * 70)

    collection = (
        db.collection("users")
        .document(USER_ID)
        .collection("ai_predictions")
    )

    # --------------------------------------------------------
    # Try created_at first
    # --------------------------------------------------------

    try:

        docs = (
            collection
            .order_by(
                "created_at",
                direction="DESCENDING"
            )
            .limit(1)
            .stream()
        )

        for doc in docs:

            return doc.to_dict()

    except Exception as e:

        print(
            "created_at query unavailable:",
            e
        )


    # --------------------------------------------------------
    # Try timestamp
    # --------------------------------------------------------

    try:

        docs = (
            collection
            .order_by(
                "timestamp",
                direction="DESCENDING"
            )
            .limit(1)
            .stream()
        )

        for doc in docs:

            return doc.to_dict()

    except Exception as e:

        print(
            "timestamp query unavailable:",
            e
        )


    # --------------------------------------------------------
    # Last fallback
    #
    # This only reads one document instead of the entire
    # collection.
    # --------------------------------------------------------

    try:

        docs = (
            collection
            .limit(1)
            .stream()
        )

        for doc in docs:

            return doc.to_dict()

    except Exception as e:

        print(
            "AI prediction read failed:",
            e
        )


    return None


# ============================================================
# CREATE TREND INSIGHT
# ============================================================

def create_trend_insight(
    feature_name,
    feature_data
):

    trend = str(
        feature_data.get(
            "trend",
            "Unknown"
        )
    )

    latest = feature_data.get(
        "latest"
    )

    change = feature_data.get(
        "change"
    )

    percentage = feature_data.get(
        "percentage_change"
    )


    # --------------------------------------------------------
    # Display name
    # --------------------------------------------------------

    names = {

        "heart_rate":
            "Heart rate",

        "systolic_bp":
            "Systolic blood pressure",

        "diastolic_bp":
            "Diastolic blood pressure",

        "activity_steps":
            "Activity",

        "calories":
            "Calories",

        "stress":
            "Stress",

        "spo2":
            "SpO2",

        "hrv":
            "HRV",

        "sleep_hours":
            "Sleep",

    }

    display_name = names.get(
        feature_name,
        feature_name.replace(
            "_",
            " "
        ).title()
    )


    # --------------------------------------------------------
    # Increasing
    # --------------------------------------------------------

    if trend.lower() == "increasing":

        if change is not None:

            message = (
                f"{display_name} is increasing "
                f"(change: {float(change):+.2f})."
            )

        else:

            message = (
                f"{display_name} is showing an "
                f"increasing trend."
            )


    # --------------------------------------------------------
    # Decreasing
    # --------------------------------------------------------

    elif trend.lower() == "decreasing":

        if change is not None:

            message = (
                f"{display_name} is decreasing "
                f"(change: {float(change):+.2f})."
            )

        else:

            message = (
                f"{display_name} is showing a "
                f"decreasing trend."
            )


    # --------------------------------------------------------
    # Stable
    # --------------------------------------------------------

    elif trend.lower() == "stable":

        message = (
            f"{display_name} is currently stable."
        )


    else:

        message = (
            f"{display_name} trend could not "
            f"be determined."
        )


    return {

        "feature": feature_name,

        "title": display_name,

        "trend": trend,

        "latest": latest,

        "change": change,

        "percentage_change": percentage,

        "message": message,

    }


# ============================================================
# CREATE HEALTH INSIGHTS
# ============================================================

def generate_insights(
    health_trend,
    ai_prediction
):

    insights = []

    warnings = []

    recommendations = []


    # ========================================================
    # AI STRESS
    # ========================================================

    predicted_stress = None

    if ai_prediction:

        raw_score = ai_prediction.get(
            "predicted_stress"
        )

        if raw_score is not None:

            try:

                predicted_stress = float(
                    raw_score
                )

            except (TypeError, ValueError):

                predicted_stress = None


    stress_level = get_stress_level(
        predicted_stress
    )


    if predicted_stress is not None:

        insights.append({

            "type": "stress",

            "title": "AI Stress Analysis",

            "message": (
                f"AI predicted stress score is "
                f"{predicted_stress:.2f} "
                f"({stress_level})."
            ),

            "score": predicted_stress,

            "level": stress_level,

        })


    # ========================================================
    # TREND ANALYSIS
    # ========================================================

    feature_results = []


    if health_trend:

        features = health_trend.get(
            "features",
            {}
        )


        if isinstance(features, dict):

            for feature_name, feature_data in features.items():

                if not isinstance(
                    feature_data,
                    dict
                ):
                    continue


                result = create_trend_insight(

                    feature_name,

                    feature_data

                )


                feature_results.append(
                    result
                )


                trend = str(
                    feature_data.get(
                        "trend",
                        ""
                    )
                ).lower()


                # ------------------------------------------------
                # Important health-related trends
                # ------------------------------------------------

                if feature_name in [
                    "systolic_bp",
                    "diastolic_bp",
                    "heart_rate",
                    "stress",
                ]:

                    if trend == "increasing":

                        warnings.append(
                            result["message"]
                        )


                insights.append({

                    "type": "trend",

                    "title": result["title"],

                    "message": result["message"],

                    "trend": result["trend"],

                    "latest": result["latest"],

                    "change": result["change"],

                })


    # ========================================================
    # STRESS RECOMMENDATIONS
    # ========================================================

    if predicted_stress is not None:

        if predicted_stress >= 80:

            recommendations.append(
                "The AI stress score is high. "
                "Continue monitoring your readings "
                "and consider taking appropriate rest "
                "or relaxation measures."
            )

        elif predicted_stress >= 60:

            recommendations.append(
                "The AI stress score is moderate. "
                "Continue monitoring your health trends "
                "and maintain regular rest and activity."
            )

        else:

            recommendations.append(
                "The AI stress score is currently low. "
                "Continue maintaining your regular "
                "healthy routine."
            )


    # ========================================================
    # TREND RECOMMENDATIONS
    # ========================================================

    if warnings:

        recommendations.append(
            "Some health measurements are showing "
            "an increasing trend. Continue monitoring "
            "future readings."
        )

    else:

        recommendations.append(
            "Current health measurements do not show "
            "a major increasing trend in the monitored "
            "features."
        )


    # ========================================================
    # OVERALL STATUS
    # ========================================================

    if predicted_stress is not None:

        if predicted_stress >= 80:

            overall_status = "Attention"

        elif predicted_stress >= 60:

            overall_status = "Monitor"

        else:

            overall_status = "Normal"

    else:

        overall_status = "Monitor"


    # ========================================================
    # RETURN RESULT
    # ========================================================

    return {

        "user_id": USER_ID,

        "overall_status":
            overall_status,

        "predicted_stress":
            predicted_stress,

        "stress_level":
            stress_level,

        "insights":
            insights,

        "warnings":
            warnings,

        "recommendations":
            recommendations,

        "feature_trends":
            feature_results,

        "created_at":
            datetime.now(
                timezone.utc
            ).isoformat(),

        "model":
            (
                ai_prediction.get(
                    "model"
                )
                if ai_prediction
                else None
            ),

        "model_version":
            (
                ai_prediction.get(
                    "model_version"
                )
                if ai_prediction
                else None
            ),

    }


# ============================================================
# SAVE INSIGHTS TO FIREBASE
# ============================================================

def save_insights(result):

    print()
    print("SAVING AI HEALTH INSIGHTS")
    print("=" * 70)


    (
        db.collection("users")
        .document(USER_ID)
        .collection("health_insights")
        .document("latest")
        .set(result)
    )


    print()
    print(
        "AI health insights saved successfully!"
    )


# ============================================================
# DISPLAY RESULT
# ============================================================

def display_result(result):

    print()
    print("=" * 70)
    print("AI HEALTH INSIGHTS")
    print("=" * 70)


    print()

    print(
        "Overall status :",
        result["overall_status"]
    )


    print(
        "Stress score   :",
        result["predicted_stress"]
    )


    print(
        "Stress level   :",
        result["stress_level"]
    )


    # --------------------------------------------------------
    # Insights
    # --------------------------------------------------------

    print()
    print(
        "INSIGHTS"
    )

    print(
        "-" * 70
    )


    for index, insight in enumerate(
        result["insights"],
        start=1
    ):

        print(
            f"{index}. "
            f"{insight['message']}"
        )


    # --------------------------------------------------------
    # Warnings
    # --------------------------------------------------------

    print()
    print(
        "WARNINGS"
    )

    print(
        "-" * 70
    )


    if result["warnings"]:

        for warning in result["warnings"]:

            print(
                "WARNING:",
                warning
            )

    else:

        print(
            "No major increasing trend detected."
        )


    # --------------------------------------------------------
    # Recommendations
    # --------------------------------------------------------

    print()
    print(
        "RECOMMENDATIONS"
    )

    print(
        "-" * 70
    )


    for recommendation in result[
        "recommendations"
    ]:

        print(
            "-",
            recommendation
        )


# ============================================================
# MAIN PROGRAM
# ============================================================

print()
print("=" * 70)
print("AI HEALTH INSIGHT GENERATOR")
print("=" * 70)


# ------------------------------------------------------------
# Load trend
# ------------------------------------------------------------

health_trend = load_health_trend()


# ------------------------------------------------------------
# Load AI prediction
# ------------------------------------------------------------

ai_prediction = load_latest_ai_prediction()


if health_trend is None:

    print()
    print(
        "ERROR: Health trend data not available."
    )

    print(
        "Run calculate_health_trends.py first."
    )

    raise SystemExit


if ai_prediction is None:

    print()
    print(
        "WARNING: AI prediction not found."
    )

    print(
        "Insights will be generated from health trends."
    )


# ------------------------------------------------------------
# Generate
# ------------------------------------------------------------

result = generate_insights(

    health_trend,

    ai_prediction

)


# ------------------------------------------------------------
# Display
# ------------------------------------------------------------

display_result(
    result
)


# ------------------------------------------------------------
# Save
# ------------------------------------------------------------

try:

    save_insights(
        result
    )

except Exception as e:

    print()
    print(
        "ERROR SAVING INSIGHTS:"
    )

    print(e)

    raise SystemExit


# ------------------------------------------------------------
# Complete
# ------------------------------------------------------------

print()
print("=" * 70)
print("AI HEALTH INSIGHT GENERATION COMPLETED")
print("=" * 70)
