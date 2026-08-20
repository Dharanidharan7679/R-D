"""
AUTO EXPLAINABLE AI SERVICE - V2

Watches the newest prediction from:
users/<USER_ID>/ai_predictions

Important:
Some versions of auto_predict.py may UPDATE an existing Firestore
document instead of creating a new document. Therefore this version
does NOT depend only on the Firestore document ID.

It checks:
    1. document ID
    2. prediction_timestamp
    3. predicted_stress

A changed timestamp/score is treated as a NEW prediction.

Run in a separate terminal:
    python auto_explain.py
"""

import time
from datetime import datetime, timezone

from firebase_config import db

from explain_health_risk import (
    USER_ID,
    get_latest_prediction,
    build_explanations,
    build_overall_explanation,
    build_cardiovascular_signal,
    save_xai_result,
)


CHECK_INTERVAL_SECONDS = 30

last_fingerprint = None


def fingerprint(prediction):
    """
    Create a value that changes when a new prediction is written,
    even if Firebase reuses the same document ID.
    """

    if prediction is None:
        return None

    prediction_id = prediction.get(
        "_document_id",
        "",
    )

    timestamp = prediction.get(
        "prediction_timestamp",
        "",
    )

    score = prediction.get(
        "predicted_stress",
        "",
    )

    level = prediction.get(
        "stress_level",
        "",
    )

    return (
        str(prediction_id),
        str(timestamp),
        str(score),
        str(level),
    )


def process_prediction(prediction):

    print()
    print("=" * 70)
    print("NEW / UPDATED AI PREDICTION DETECTED")
    print("=" * 70)

    print(
        f"Prediction ID : "
        f"{prediction.get('_document_id')}"
    )

    print(
        f"Stress Score  : "
        f"{prediction.get('predicted_stress')}"
    )

    print(
        f"Stress Level  : "
        f"{prediction.get('stress_level')}"
    )

    print()
    print("Calculating SHAP explanation...")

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

    save_xai_result(
        prediction,
        explanations,
        overall_explanation,
        cardiovascular_signal,
    )

    print()
    print("TOP XAI CONTRIBUTORS")
    print("-" * 70)

    ranked = sorted(
        explanations.values(),
        key=lambda item:
        item["absolute_shap_impact"],
        reverse=True,
    )

    for index, item in enumerate(
        ranked[:5],
        start=1,
    ):
        print(
            f"{index}. "
            f"{item['display_name']:<25}"
            f"SHAP: "
            f"{item['shap_contribution']:+.4f}"
        )

        print(
            f"   Direction: "
            f"{item['direction']}"
        )

    print()
    print("XAI RESULT SAVED TO FIREBASE")
    print("-" * 70)

    print(
        f"users/{USER_ID}/"
        "explainable_ai/latest"
    )


def main():

    global last_fingerprint

    print()
    print("=" * 70)
    print("AUTOMATIC EXPLAINABLE AI SERVICE V2")
    print("=" * 70)

    print()
    print(
        f"Device/User ID       : {USER_ID}"
    )

    print(
        "AI prediction source : ai_predictions"
    )

    print(
        "XAI destination       : "
        "explainable_ai/latest"
    )

    print(
        f"Check interval       : "
        f"{CHECK_INTERVAL_SECONDS} seconds"
    )

    print()
    print(
        "Waiting for new or updated AI predictions..."
    )

    print(
        "Press CTRL + C to stop."
    )

    # --------------------------------------------------------
    # Establish the current baseline.
    # --------------------------------------------------------

    try:
        current = get_latest_prediction()

        if current is not None:

            last_fingerprint = fingerprint(
                current
            )

            print()
            print(
                "Current prediction found."
            )

            print(
                f"Current stress : "
                f"{current.get('predicted_stress')}"
            )

            print(
                f"Current level  : "
                f"{current.get('stress_level')}"
            )

            print()
            print(
                "Waiting for a NEW/UPDATED prediction..."
            )

        else:

            print()
            print(
                "No prediction currently exists."
            )

            print(
                "Waiting for auto_predict.py..."
            )

    except Exception as error:

        print()
        print(
            "Initial Firebase read failed:"
        )

        print(
            f"{type(error).__name__}: {error}"
        )

    # --------------------------------------------------------
    # Continuous monitoring
    # --------------------------------------------------------

    while True:

        try:

            prediction = (
                get_latest_prediction()
            )

            if prediction is None:

                print(
                    "\rNo AI prediction available...",
                    end="",
                    flush=True,
                )

            else:

                current_fingerprint = (
                    fingerprint(
                        prediction
                    )
                )

                if (
                    current_fingerprint
                    != last_fingerprint
                ):

                    process_prediction(
                        prediction
                    )

                    last_fingerprint = (
                        current_fingerprint
                    )

                else:

                    print(
                        "\rWaiting for newer "
                        "AI prediction...",
                        end="",
                        flush=True,
                    )

        except KeyboardInterrupt:

            print()
            print()
            print("=" * 70)
            print(
                "AUTOMATIC XAI SERVICE STOPPED"
            )
            print("=" * 70)

            break

        except Exception as error:

            print()
            print()
            print("=" * 70)
            print("XAI SERVICE ERROR")
            print("=" * 70)

            print(
                f"{type(error).__name__}: "
                f"{error}"
            )

            print()
            print(
                "Retrying..."
            )

        time.sleep(
            CHECK_INTERVAL_SECONDS
        )


if __name__ == "__main__":
    main()
