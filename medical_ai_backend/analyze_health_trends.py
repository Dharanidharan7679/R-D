import pandas as pd
from firebase_config import db


# ============================================================
# CONFIGURATION
# ============================================================

USER_ID = "6C:B3:61:9F:5C:41"

MAX_RECORDS = 50


# ============================================================
# LOAD RECENT HEALTH DATA
# ============================================================

def load_health_data():

    print()
    print("Reading recent Firebase health data...")

    query = (
        db.collection("users")
        .document(USER_ID)
        .collection("health_data")
        .order_by(
            "timestamp",
            direction="DESCENDING",
        )
        .limit(MAX_RECORDS)
    )

    docs = query.stream()

    records = []

    for doc in docs:

        data = doc.to_dict()

        data["record_id"] = doc.id

        records.append(data)

    return pd.DataFrame(records)


# ============================================================
# LOAD DATA
# ============================================================

print()
print("=" * 70)
print("HEALTH TREND ANALYSIS")
print("=" * 70)


df = load_health_data()


# ============================================================
# CHECK DATA
# ============================================================

if df.empty:

    print()
    print("No health data found.")

    raise SystemExit


print()
print(
    "Recent records loaded:",
    len(df),
)


# ============================================================
# SHOW AVAILABLE FIELDS
# ============================================================

print()
print("=" * 70)
print("AVAILABLE FIELDS")
print("=" * 70)


print(
    df.columns.tolist()
)


# ============================================================
# CONVERT TIMESTAMP
# ============================================================

if "timestamp" in df.columns:

    df["timestamp"] = pd.to_datetime(

        df["timestamp"],

        utc=True,

        errors="coerce",
    )


    df = df.sort_values(
        "timestamp"
    )


# ============================================================
# FIREBASE → PYTHON FIELD MAPPING
# ============================================================

field_mapping = {

    "heartRate": "heart_rate",

    "systolicBP": "systolic_bp",

    "diastolicBP": "diastolic_bp",

    "activity": "activity_steps",

    "calories": "calories",

}


df = df.rename(
    columns=field_mapping
)


# ============================================================
# FEATURES
# ============================================================

trend_features = [

    "heart_rate",

    "systolic_bp",

    "diastolic_bp",

    "activity_steps",

    "calories",

]


available_features = [

    feature

    for feature in trend_features

    if feature in df.columns

]


print()
print("=" * 70)
print("TREND FEATURES")
print("=" * 70)


for feature in available_features:

    print(
        "✓",
        feature,
    )


# ============================================================
# CONVERT NUMERIC
# ============================================================

for feature in available_features:

    df[feature] = pd.to_numeric(

        df[feature],

        errors="coerce",
    )


# ============================================================
# DISPLAY RECENT DATA
# ============================================================

print()
print("=" * 70)
print("RECENT HEALTH DATA")
print("=" * 70)


display_columns = [

    "timestamp",

] + available_features


display_columns = [

    column

    for column in display_columns

    if column in df.columns

]


print(

    df[display_columns]

    .tail(20)

    .to_string(index=False)

)


# ============================================================
# BASIC STATISTICS
# ============================================================

print()
print("=" * 70)
print("HEALTH DATA STATISTICS")
print("=" * 70)


print(

    df[available_features]

    .describe()

    .round(2)

    .to_string()

)


# ============================================================
# TREND ANALYSIS
# ============================================================

print()
print("=" * 70)
print("INITIAL TREND ANALYSIS")
print("=" * 70)


for feature in available_features:

    values = (

        df[feature]

        .dropna()

    )


    if len(values) < 2:

        print()

        print(
            feature,
            ": Not enough data",
        )

        continue


    first_value = values.iloc[0]

    last_value = values.iloc[-1]


    difference = (

        last_value

        -

        first_value

    )


    if difference > 0:

        trend = "Increasing"

    elif difference < 0:

        trend = "Decreasing"

    else:

        trend = "Stable"


    print()

    print(
        feature
    )

    print(
        f"First : {first_value:.2f}"
    )

    print(
        f"Latest: {last_value:.2f}"
    )

    print(
        f"Change: {difference:+.2f}"
    )

    print(
        f"Trend : {trend}"
    )


# ============================================================
# COMPLETE
# ============================================================

print()
print("=" * 70)
print("TREND ANALYSIS COMPLETED")
print("=" * 70)