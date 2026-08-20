import pandas as pd
import numpy as np
from firebase_config import db


# ============================================================
# CONFIGURATION
# ============================================================

USER_ID = "6C:B3:61:9F:5C:41"

RECORD_LIMIT = 50


# ============================================================
# LOAD RECENT FIREBASE DATA
# ============================================================

def load_health_data():

    print()
    print("=" * 70)
    print("LOADING HEALTH DATA")
    print("=" * 70)

    query = (
        db.collection("users")
        .document(USER_ID)
        .collection("health_data")
        .order_by(
            "timestamp",
            direction="DESCENDING"
        )
        .limit(RECORD_LIMIT)
    )

    docs = query.stream()

    records = []

    for doc in docs:

        data = doc.to_dict()

        data["record_id"] = doc.id

        records.append(data)

    return pd.DataFrame(records)


# ============================================================
# NORMALIZE FIREBASE FIELD NAMES
# ============================================================

def normalize_columns(df):

    rename_map = {

        "heartRate": "heart_rate",

        "systolicBP": "systolic_bp",

        "diastolicBP": "diastolic_bp",

        "activity": "activity_steps",

    }

    return df.rename(
        columns=rename_map
    )


# ============================================================
# CALCULATE SINGLE FEATURE TREND
# ============================================================

def calculate_trend(df, feature):

    if feature not in df.columns:

        return None


    values = (

        pd.to_numeric(
            df[feature],
            errors="coerce"
        )
        .dropna()
    )


    if len(values) < 3:

        return None


    # --------------------------------------------------------
    # Statistics
    # --------------------------------------------------------

    first_value = float(values.iloc[0])

    latest_value = float(values.iloc[-1])

    average = float(values.mean())

    minimum = float(values.min())

    maximum = float(values.max())


    change = latest_value - first_value


    # --------------------------------------------------------
    # Percentage change
    # --------------------------------------------------------

    if first_value != 0:

        percentage_change = (
            change / abs(first_value)
        ) * 100

    else:

        percentage_change = 0.0


    # --------------------------------------------------------
    # Linear trend
    #
    # Positive slope = increasing
    # Negative slope = decreasing
    # Near zero = stable
    # --------------------------------------------------------

    x = np.arange(len(values))

    slope = float(
        np.polyfit(
            x,
            values.to_numpy(),
            1
        )[0]
    )


    # --------------------------------------------------------
    # Determine trend
    # --------------------------------------------------------

    # Relative slope makes the calculation less dependent
    # on the unit of the measurement.

    relative_slope = (

        slope /

        max(
            abs(average),
            0.0001
        )

    ) * 100


    if relative_slope > 0.10:

        trend = "Increasing"

    elif relative_slope < -0.10:

        trend = "Decreasing"

    else:

        trend = "Stable"


    # --------------------------------------------------------
    # Trend strength
    # --------------------------------------------------------

    if abs(relative_slope) >= 1.0:

        strength = "Strong"

    elif abs(relative_slope) >= 0.30:

        strength = "Moderate"

    else:

        strength = "Weak"


    return {

        "feature": feature,

        "first": round(first_value, 2),

        "latest": round(latest_value, 2),

        "average": round(average, 2),

        "minimum": round(minimum, 2),

        "maximum": round(maximum, 2),

        "change": round(change, 2),

        "percentage_change": round(
            percentage_change,
            2
        ),

        "slope": round(
            slope,
            6
        ),

        "trend": trend,

        "strength": strength,

        "sample_count": int(len(values)),

    }


# ============================================================
# MAIN
# ============================================================

print()
print("=" * 70)
print("HEALTH TREND ANALYSIS - V2")
print("=" * 70)


df = load_health_data()


if df.empty:

    print()
    print("No health data found.")

    raise SystemExit


print()
print(
    "Records loaded:",
    len(df)
)


# ============================================================
# TIMESTAMP
# ============================================================

if "timestamp" in df.columns:

    df["timestamp"] = pd.to_datetime(

        df["timestamp"],

        utc=True,

        errors="coerce"

    )


    df = df.sort_values(
        "timestamp"
    )


# ============================================================
# NORMALIZE FIELD NAMES
# ============================================================

df = normalize_columns(df)


# ============================================================
# FEATURES
# ============================================================

features = [

    "heart_rate",

    "systolic_bp",

    "diastolic_bp",

    "activity_steps",

    "calories",

    "stress",

]


# ============================================================
# SHOW AVAILABLE FEATURES
# ============================================================

print()
print("=" * 70)
print("FEATURE AVAILABILITY")
print("=" * 70)


available_features = []


for feature in features:

    if feature in df.columns:

        print(
            "[OK]",
            feature
        )

        available_features.append(
            feature
        )

    else:

        print(
            "[XX]",
            feature,
            "(not available)"
        )


# ============================================================
# CALCULATE TRENDS
# ============================================================

trend_results = {}


print()
print("=" * 70)
print("TREND RESULTS")
print("=" * 70)


for feature in available_features:

    result = calculate_trend(
        df,
        feature
    )


    if result is None:

        print()
        print(
            feature,
            ": Not enough valid data"
        )

        continue


    trend_results[feature] = result


    print()

    print(
        feature.upper()
    )

    print(
        "-" * 40
    )

    print(
        f"First value       : {result['first']}"
    )

    print(
        f"Latest value      : {result['latest']}"
    )

    print(
        f"Average           : {result['average']}"
    )

    print(
        f"Minimum           : {result['minimum']}"
    )

    print(
        f"Maximum           : {result['maximum']}"
    )

    print(
        f"Change            : {result['change']:+.2f}"
    )

    print(
        f"Percentage change : "
        f"{result['percentage_change']:+.2f}%"
    )

    print(
        f"Trend             : {result['trend']}"
    )

    print(
        f"Strength          : {result['strength']}"
    )


# ============================================================
# OVERALL TREND
# ============================================================

print()
print("=" * 70)
print("OVERALL HEALTH TREND")
print("=" * 70)


increasing = 0

decreasing = 0

stable = 0


for result in trend_results.values():

    if result["trend"] == "Increasing":

        increasing += 1

    elif result["trend"] == "Decreasing":

        decreasing += 1

    else:

        stable += 1


if increasing > decreasing:

    overall_trend = "Increasing"

elif decreasing > increasing:

    overall_trend = "Decreasing"

else:

    overall_trend = "Stable"


print(
    "Increasing features:",
    increasing
)

print(
    "Decreasing features:",
    decreasing
)

print(
    "Stable features:",
    stable
)

print()

print(
    "Overall trend:",
    overall_trend
)


# ============================================================
# SAVE TREND RESULT TO FIREBASE
# ============================================================

print()
print("=" * 70)
print("SAVING TREND ANALYSIS")
print("=" * 70)


trend_document = {

    "user_id": USER_ID,

    "overall_trend": overall_trend,

    "increasing_count": increasing,

    "decreasing_count": decreasing,

    "stable_count": stable,

    "sample_size": len(df),

    "features": trend_results,

    "created_at": pd.Timestamp.now(
        tz="UTC"
    ).isoformat(),

}


try:

    (
        db.collection("users")
        .document(USER_ID)
        .collection("health_trends")
        .document("latest")
        .set(
            trend_document
        )
    )


    print()
    print(
        "Health trend saved successfully!"
    )


except Exception as e:

    print()
    print(
        "Failed to save trend:"
    )

    print(e)


# ============================================================
# COMPLETE
# ============================================================

print()
print("=" * 70)
print("HEALTH TREND ANALYSIS V2 COMPLETED")
print("=" * 70)
