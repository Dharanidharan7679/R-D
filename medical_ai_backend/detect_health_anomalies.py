"""
HEALTH ANOMALY DETECTION
------------------------
Reads the latest health_data records from Firebase, builds a personal
recent baseline, detects unusual changes, and saves the result to:

users/<device_id>/health_anomalies/latest

This is an R&D monitoring module. It is NOT a medical diagnosis system.
"""

import os
from datetime import datetime, timezone

import firebase_admin
from firebase_admin import credentials, firestore


# ============================================================
# CONFIGURATION
# ============================================================

DEVICE_ID = "6C:B3:61:9F:5C:41"

# Number of recent records used for the personal baseline.
MAX_RECORDS = 50

# Number of most-recent records used to estimate the current value.
CURRENT_RECORDS = 5

# Project-level anomaly thresholds.
# These are engineering thresholds, NOT medical diagnostic limits.
MONITOR_PERCENT = 15.0
ATTENTION_PERCENT = 30.0

# Firebase service-account file.
SERVICE_ACCOUNT_FILE = os.getenv(
    "FIREBASE_SERVICE_ACCOUNT",
    "serviceAccountKey.json",
)


# ============================================================
# FIREBASE
# ============================================================

def initialize_firebase():
    if not firebase_admin._apps:
        if not os.path.exists(SERVICE_ACCOUNT_FILE):
            raise FileNotFoundError(
                f"Firebase service account not found: "
                f"{SERVICE_ACCOUNT_FILE}"
            )

        cred = credentials.Certificate(
            SERVICE_ACCOUNT_FILE
        )

        firebase_admin.initialize_app(cred)

    return firestore.client()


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


def normalize_timestamp(value):
    if value is None:
        return None

    if isinstance(value, datetime):
        if value.tzinfo is None:
            return value.replace(
                tzinfo=timezone.utc
            )

        return value.astimezone(timezone.utc)

    if hasattr(value, "to_datetime"):
        dt = value.to_datetime()

        if dt.tzinfo is None:
            dt = dt.replace(
                tzinfo=timezone.utc
            )

        return dt.astimezone(timezone.utc)

    try:
        dt = datetime.fromisoformat(
            str(value).replace(
                "Z",
                "+00:00",
            )
        )

        if dt.tzinfo is None:
            dt = dt.replace(
                tzinfo=timezone.utc
            )

        return dt.astimezone(timezone.utc)

    except Exception:
        return None


def first_value(data, keys):
    """
    Supports the field names already used in the project and
    common alternate names.
    """

    for key in keys:
        if key in data and data[key] is not None:
            return data[key]

    return None


# ============================================================
# READ FIREBASE HEALTH DATA
# ============================================================

def load_recent_health_data(db):
    print()
    print("=" * 70)
    print("READING RECENT FIREBASE HEALTH DATA")
    print("=" * 70)

    collection = (
        db.collection("users")
        .document(DEVICE_ID)
        .collection("health_data")
    )

    # Read only the latest records to avoid unnecessary Firestore reads.
    try:
        docs = (
            collection
            .order_by(
                "timestamp",
                direction=firestore.Query.DESCENDING,
            )
            .limit(MAX_RECORDS)
            .stream()
        )

        records = []

        for doc in docs:
            data = doc.to_dict()

            timestamp = normalize_timestamp(
                data.get("timestamp")
            )

            if timestamp is None:
                continue

            data["_document_id"] = doc.id
            data["_timestamp"] = timestamp

            records.append(data)

    except Exception as exc:
        print()
        print("ERROR READING FIREBASE:")
        print(exc)
        return []

    # Defensive local sorting.
    records.sort(
        key=lambda row: row["_timestamp"],
        reverse=True,
    )

    print()
    print(
        f"Recent records loaded: {len(records)}"
    )

    return records


# ============================================================
# EXTRACT FEATURE SERIES
# ============================================================

FEATURE_MAP = {
    "heart_rate": [
        "heartRate",
        "heart_rate",
    ],

    "systolic_bp": [
        "systolicBP",
        "systolic_bp",
    ],

    "diastolic_bp": [
        "diastolicBP",
        "diastolic_bp",
    ],

    "activity_steps": [
        "activity",
        "activity_steps",
        "steps",
    ],

    "calories": [
        "calories",
        "calorie",
    ],

    "stress": [
        "stress",
        "stress_score",
    ],
}


def build_feature_series(records):
    result = {}

    for feature, keys in FEATURE_MAP.items():

        values = []

        for record in records:

            value = first_value(
                record,
                keys,
            )

            value = to_float(value)

            if value is None:
                continue

            values.append(
                {
                    "value": value,
                    "timestamp": record[
                        "_timestamp"
                    ],
                    "record_id": record[
                        "_document_id"
                    ],
                }
            )

        # Newest first.
        values.sort(
            key=lambda item: item["timestamp"],
            reverse=True,
        )

        result[feature] = values

    return result


# ============================================================
# ANOMALY CALCULATION
# ============================================================

def calculate_anomaly(feature, values):

    if not values:
        return {
            "status": "NO_DATA",
            "baseline": None,
            "current": None,
            "change": None,
            "percentage_change": None,
            "current_timestamp": None,
            "source_record_id": None,
        }

    current_values = values[
        :CURRENT_RECORDS
    ]

    current = sum(
        item["value"]
        for item in current_values
    ) / len(current_values)

    # Use older recent records as the personal baseline when possible.
    baseline_values = values[
        CURRENT_RECORDS:
    ]

    if len(baseline_values) < 5:
        baseline_values = values

    baseline = sum(
        item["value"]
        for item in baseline_values
    ) / len(baseline_values)

    change = current - baseline

    if abs(baseline) < 1e-9:
        percentage_change = 0.0
    else:
        percentage_change = (
            abs(change) / abs(baseline)
        ) * 100.0

    if percentage_change >= ATTENTION_PERCENT:
        status = "ATTENTION"

    elif percentage_change >= MONITOR_PERCENT:
        status = "MONITOR"

    else:
        status = "NORMAL"

    return {
        "status": status,
        "baseline": round(baseline, 2),
        "current": round(current, 2),
        "change": round(change, 2),
        "percentage_change": round(
            percentage_change,
            2,
        ),
        "current_timestamp": (
            current_values[0][
                "timestamp"
            ].isoformat()
        ),
        "source_record_id": (
            current_values[0][
                "record_id"
            ]
        ),
    }


# ============================================================
# OVERALL STATUS
# ============================================================

STATUS_PRIORITY = {
    "NO_DATA": 0,
    "NORMAL": 1,
    "MONITOR": 2,
    "ATTENTION": 3,
}


def calculate_overall_status(results):

    usable = [
        result
        for result in results.values()
        if result["status"] != "NO_DATA"
    ]

    if not usable:
        return "NO_DATA"

    highest = max(
        usable,
        key=lambda result:
        STATUS_PRIORITY[
            result["status"]
        ],
    )

    return highest["status"]


# ============================================================
# SAVE RESULT
# ============================================================

def save_anomaly_result(
    db,
    results,
    overall_status,
    records_count,
):

    ref = (
        db.collection("users")
        .document(DEVICE_ID)
        .collection("health_anomalies")
        .document("latest")
    )

    payload = {
        "device_id": DEVICE_ID,
        "overall_status": overall_status,
        "records_analyzed": records_count,
        "features": results,
        "generated_at": datetime.now(
            timezone.utc
        ),
        "module": "health_anomaly_detection",
        "version": "v1",
    }

    ref.set(payload)

    print()
    print("=" * 70)
    print("ANOMALY RESULT SAVED TO FIREBASE")
    print("=" * 70)

    print(
        "Path: users/"
        f"{DEVICE_ID}/health_anomalies/latest"
    )


# ============================================================
# DISPLAY
# ============================================================

DISPLAY_NAMES = {
    "heart_rate": "Heart Rate",
    "systolic_bp": "Systolic BP",
    "diastolic_bp": "Diastolic BP",
    "activity_steps": "Activity Steps",
    "calories": "Calories",
    "stress": "Stress",
}


def print_result(
    results,
    overall_status,
):

    print()
    print("=" * 70)
    print("HEALTH ANOMALY ANALYSIS")
    print("=" * 70)

    print()
    print(
        f"Overall Status : {overall_status}"
    )

    for feature in FEATURE_MAP:

        result = results[feature]

        print()
        print(
            DISPLAY_NAMES[feature]
        )
        print("-" * 40)

        if result["status"] == "NO_DATA":
            print("No usable data")
            continue

        print(
            f"Baseline       : "
            f"{result['baseline']}"
        )

        print(
            f"Current        : "
            f"{result['current']}"
        )

        print(
            f"Change         : "
            f"{result['change']:+.2f}"
        )

        print(
            f"Change %       : "
            f"{result['percentage_change']:+.2f}%"
        )

        print(
            f"Status         : "
            f"{result['status']}"
        )


# ============================================================
# MAIN
# ============================================================

def main():

    print()
    print("=" * 70)
    print("HEALTH ANOMALY DETECTION")
    print("=" * 70)

    try:
        db = initialize_firebase()

        records = load_recent_health_data(
            db
        )

        if not records:
            print()
            print(
                "No usable health records found."
            )
            return

        feature_series = (
            build_feature_series(
                records
            )
        )

        results = {}

        for feature in FEATURE_MAP:

            results[feature] = (
                calculate_anomaly(
                    feature,
                    feature_series[
                        feature
                    ],
                )
            )

        overall_status = (
            calculate_overall_status(
                results
            )
        )

        print_result(
            results,
            overall_status,
        )

        save_anomaly_result(
            db,
            results,
            overall_status,
            len(records),
        )

        print()
        print("=" * 70)
        print(
            "HEALTH ANOMALY DETECTION COMPLETED"
        )
        print("=" * 70)

    except KeyboardInterrupt:
        print()
        print(
            "Analysis stopped by user."
        )

    except Exception as exc:
        print()
        print("=" * 70)
        print("ERROR")
        print("=" * 70)
        print(exc)


if __name__ == "__main__":
    main()
