import os
import joblib
import pandas as pd

from xgboost import XGBClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
)


# ============================================================
# CONFIGURATION
# ============================================================

DATASET_PATH = "dataset/stress_training_data.csv"

MODEL_PATH = "stress_xgboost_classifier_v2.pkl"

IMPORTANCE_PATH = "stress_classifier_v2_feature_importance.csv"


# ============================================================
# LIVE-COMPATIBLE FEATURES
# ============================================================

BASE_FEATURES = [
    "heart_rate",
    "systolic_bp",
    "diastolic_bp",
    "activity_steps",
    "calories",
]


ENGINEERED_FEATURES = [
    "pulse_pressure",
    "mean_arterial_pressure",
]


FEATURES = BASE_FEATURES + ENGINEERED_FEATURES


# ============================================================
# STRESS CLASSES
# ============================================================

def classify_stress(stress):

    if stress < 40:
        return 0

    elif stress <= 60:
        return 1

    else:
        return 2


CLASS_NAMES = {
    0: "Low",
    1: "Moderate",
    2: "High",
}


# ============================================================
# LOAD DATASET
# ============================================================

print()
print("=" * 70)
print("LOADING V2 STRESS DATASET")
print("=" * 70)


if not os.path.exists(DATASET_PATH):

    raise FileNotFoundError(
        f"Dataset not found: {DATASET_PATH}"
    )


df = pd.read_csv(DATASET_PATH)


print()
print("Total records:", len(df))


# ============================================================
# CHECK COLUMNS
# ============================================================

required_columns = BASE_FEATURES + ["stress"]

missing_columns = [
    column
    for column in required_columns
    if column not in df.columns
]


if missing_columns:

    raise ValueError(
        "Missing required columns: "
        + str(missing_columns)
    )


print()
print("All required columns found.")


# ============================================================
# CONVERT TO NUMERIC
# ============================================================

for column in required_columns:

    df[column] = pd.to_numeric(
        df[column],
        errors="coerce"
    )


# ============================================================
# REMOVE MISSING VALUES
# ============================================================

print()
print("=" * 70)
print("DATA CLEANING")
print("=" * 70)


before = len(df)


df = df.dropna(
    subset=required_columns
)


after = len(df)


print()
print("Rows before cleaning:", before)
print("Rows after cleaning :", after)
print("Rows removed        :", before - after)


# ============================================================
# ENGINEERED FEATURES
# ============================================================

print()
print("=" * 70)
print("CREATING ENGINEERED FEATURES")
print("=" * 70)


# Pulse pressure

df["pulse_pressure"] = (
    df["systolic_bp"]
    -
    df["diastolic_bp"]
)


# Mean arterial pressure

df["mean_arterial_pressure"] = (
    df["diastolic_bp"]
    +
    (
        df["pulse_pressure"]
        /
        3
    )
)


print()
print(
    "pulse_pressure created."
)

print(
    "mean_arterial_pressure created."
)


# ============================================================
# CREATE TARGET
# ============================================================

df["stress_class"] = df["stress"].apply(
    classify_stress
)


# ============================================================
# CLASS DISTRIBUTION
# ============================================================

print()
print("=" * 70)
print("STRESS CLASS DISTRIBUTION")
print("=" * 70)


class_counts = (
    df["stress_class"]
    .value_counts()
    .sort_index()
)


for class_id, count in class_counts.items():

    print(
        f"{CLASS_NAMES[class_id]:10s}: {count}"
    )


# ============================================================
# FEATURES / TARGET
# ============================================================

X = df[FEATURES]

y = df["stress_class"]


# ============================================================
# TRAIN / TEST SPLIT
# ============================================================

print()
print("=" * 70)
print("DATA SPLIT")
print("=" * 70)


X_train, X_test, y_train, y_test = train_test_split(

    X,
    y,

    test_size=0.20,

    random_state=42,

    stratify=y,
)


print()
print("Training records:", len(X_train))
print("Testing records :", len(X_test))


# ============================================================
# CLASS WEIGHTS
# ============================================================

print()
print("=" * 70)
print("CALCULATING CLASS WEIGHTS")
print("=" * 70)


train_counts = (
    y_train
    .value_counts()
    .sort_index()
)


total = len(y_train)

number_of_classes = 3


class_weights = {}


for class_id, count in train_counts.items():

    weight = (
        total
        /
        (
            number_of_classes
            *
            count
        )
    )

    class_weights[class_id] = weight

    print(
        f"{CLASS_NAMES[class_id]:10s}: "
        f"{weight:.4f}"
    )


sample_weights = y_train.map(
    class_weights
).values


# ============================================================
# TRAIN XGBOOST
# ============================================================

print()
print("=" * 70)
print("TRAINING V2 XGBOOST CLASSIFIER")
print("=" * 70)


model = XGBClassifier(

    objective="multi:softprob",

    num_class=3,

    n_estimators=400,

    max_depth=5,

    learning_rate=0.04,

    subsample=0.85,

    colsample_bytree=0.85,

    min_child_weight=3,

    gamma=0.1,

    reg_lambda=2.0,

    random_state=42,

    eval_metric="mlogloss",

    tree_method="hist",
)


model.fit(

    X_train,

    y_train,

    sample_weight=sample_weights,
)


print()
print("Training completed.")


# ============================================================
# PREDICTION
# ============================================================

y_pred = model.predict(
    X_test
)


# ============================================================
# PERFORMANCE
# ============================================================

accuracy = accuracy_score(
    y_test,
    y_pred
)


print()
print("=" * 70)
print("V2 MODEL PERFORMANCE")
print("=" * 70)


print()
print(
    f"Accuracy : {accuracy:.4f}"
)


# ============================================================
# CLASSIFICATION REPORT
# ============================================================

print()
print("CLASSIFICATION REPORT")
print("-" * 70)


print(
    classification_report(

        y_test,

        y_pred,

        target_names=[
            "Low",
            "Moderate",
            "High",
        ],

        zero_division=0,
    )
)


# ============================================================
# CONFUSION MATRIX
# ============================================================

print()
print("CONFUSION MATRIX")
print("-" * 70)


cm = confusion_matrix(
    y_test,
    y_pred,
)


print(cm)


# ============================================================
# FEATURE IMPORTANCE
# ============================================================

print()
print("=" * 70)
print("V2 FEATURE IMPORTANCE")
print("=" * 70)


importance = pd.DataFrame({

    "feature": FEATURES,

    "importance":
        model.feature_importances_,

})


importance = importance.sort_values(
    "importance",
    ascending=False,
)


print()
print(
    importance.to_string(
        index=False
    )
)


# ============================================================
# SAVE MODEL
# ============================================================

joblib.dump(
    model,
    MODEL_PATH,
)


print()
print("=" * 70)
print("V2 MODEL SAVED")
print("=" * 70)


print(
    MODEL_PATH
)


# ============================================================
# SAVE FEATURE IMPORTANCE
# ============================================================

importance.to_csv(
    IMPORTANCE_PATH,
    index=False,
)


print(
    IMPORTANCE_PATH
)


# ============================================================
# SAMPLE PREDICTIONS
# ============================================================

print()
print("=" * 70)
print("V2 SAMPLE PREDICTIONS")
print("=" * 70)


sample = X_test.head(20)

sample_predictions = model.predict(
    sample
)


for i, prediction in enumerate(
    sample_predictions
):

    class_id = int(
        prediction
    )

    print(
        f"Sample {i + 1:02d}: "
        f"{CLASS_NAMES[class_id]}"
    )


# ============================================================
# COMPLETE
# ============================================================

print()
print("=" * 70)
print("V2 TRAINING COMPLETED")
print("=" * 70)
