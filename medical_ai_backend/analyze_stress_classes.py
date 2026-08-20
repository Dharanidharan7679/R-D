import pandas as pd


DATASET_PATH = "dataset/stress_training_data.csv"


FEATURES = [
    "heart_rate",
    "systolic_bp",
    "diastolic_bp",
    "activity_steps",
    "calories",
]


# ============================================================
# LOAD DATA
# ============================================================

df = pd.read_csv(DATASET_PATH)


# ============================================================
# CREATE STRESS CLASS
# ============================================================

def classify_stress(stress):

    if stress < 40:
        return "Low"

    elif stress <= 60:
        return "Moderate"

    else:
        return "High"


df["stress_level"] = df["stress"].apply(
    classify_stress
)


# ============================================================
# CLASS COUNTS
# ============================================================

print()
print("=" * 70)
print("STRESS CLASS COUNTS")
print("=" * 70)

print(
    df["stress_level"].value_counts()
)


# ============================================================
# FEATURE MEANS
# ============================================================

print()
print("=" * 70)
print("AVERAGE HEALTH FEATURES BY STRESS LEVEL")
print("=" * 70)

means = (
    df.groupby("stress_level")[FEATURES]
    .mean()
    .reindex(["Low", "Moderate", "High"])
)


print()
print(
    means.to_string()
)


# ============================================================
# FEATURE MEDIANS
# ============================================================

print()
print("=" * 70)
print("MEDIAN HEALTH FEATURES BY STRESS LEVEL")
print("=" * 70)

medians = (
    df.groupby("stress_level")[FEATURES]
    .median()
    .reindex(["Low", "Moderate", "High"])
)


print()
print(
    medians.to_string()
)


# ============================================================
# MIN / MAX
# ============================================================

print()
print("=" * 70)
print("FEATURE RANGES")
print("=" * 70)


for level in [
    "Low",
    "Moderate",
    "High",
]:

    print()
    print(
        f"--- {level} ---"
    )

    subset = df[
        df["stress_level"] == level
    ]

    for feature in FEATURES:

        print(
            f"{feature:18s}"
            f" min={subset[feature].min():.2f}"
            f" max={subset[feature].max():.2f}"
        )


print()
print("=" * 70)
print("ANALYSIS COMPLETED")
print("=" * 70)
