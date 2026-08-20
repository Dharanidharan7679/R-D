import os
import json
import joblib
import numpy as np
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

MODEL_PATH = "stress_xgboost_classifier.pkl"

FEATURES_PATH = "stress_classifier_features.json"

IMPORTANCE_PATH = "stress_classifier_feature_importance.csv"


FEATURES = [
    "heart_rate",
    "systolic_bp",
    "diastolic_bp",
    "activity_steps",
    "calories",
]


# ============================================================
# STRESS CLASSIFICATION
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
print("LOADING STRESS CLASSIFICATION DATASET")
print("=" * 70)

if not os.path.exists(DATASET_PATH):

    raise FileNotFoundError(
        f"Dataset not found: {DATASET_PATH}"
    )


df = pd.read_csv(DATASET_PATH)


print()
print("Total records:", len(df))


# ============================================================
# CHECK REQUIRED COLUMNS
# ============================================================

required_columns = FEATURES + ["stress"]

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
print("All required columns found successfully.")


# ============================================================
# DATA CLEANING
# ============================================================

print()
print("=" * 70)
print("DATA CLEANING")
print("=" * 70)


# Convert features to numeric

for column in FEATURES + ["stress"]:

    df[column] = pd.to_numeric(
        df[column],
        errors="coerce"
    )


print()
print("Missing values before cleaning:")

print(
    df[required_columns]
    .isna()
    .sum()
)


# Remove rows with missing required values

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
# CREATE STRESS CLASSES
# ============================================================

df["stress_class"] = df["stress"].apply(
    classify_stress
)


# ============================================================
# SHOW CLASS DISTRIBUTION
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
        f"{CLASS_NAMES[class_id]:10s}: "
        f"{count}"
    )


# ============================================================
# FEATURES AND TARGET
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
# CALCULATE CLASS WEIGHTS
# ============================================================

print()
print("=" * 70)
print("CLASS WEIGHTS")
print("=" * 70)


class_counts_train = (
    y_train.value_counts()
    .sort_index()
)


total_train = len(y_train)

number_of_classes = len(
    class_counts_train
)


class_weights = {}


for class_id, count in class_counts_train.items():

    weight = (
        total_train
        /
        (
            number_of_classes
            * count
        )
    )

    class_weights[class_id] = weight

    print(
        f"{CLASS_NAMES[class_id]:10s}: "
        f"{weight:.4f}"
    )


# ============================================================
# SAMPLE WEIGHTS
# ============================================================

sample_weights = y_train.map(
    class_weights
).values


# ============================================================
# TRAIN XGBOOST CLASSIFIER
# ============================================================

print()
print("=" * 70)
print("TRAINING XGBOOST CLASSIFIER")
print("=" * 70)


model = XGBClassifier(

    objective="multi:softprob",

    num_class=3,

    n_estimators=300,

    max_depth=6,

    learning_rate=0.05,

    subsample=0.8,

    colsample_bytree=0.8,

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
print("Training completed successfully.")


# ============================================================
# PREDICTION
# ============================================================

y_pred = model.predict(
    X_test
)


# ============================================================
# ACCURACY
# ============================================================

accuracy = accuracy_score(
    y_test,
    y_pred
)


print()
print("=" * 70)
print("MODEL PERFORMANCE")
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
print("FEATURE IMPORTANCE")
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
print("MODEL SAVED")
print("=" * 70)


print(
    MODEL_PATH
)


# ============================================================
# SAVE FEATURE INFORMATION
# ============================================================

feature_information = {

    "features": FEATURES,

    "classes": {
        "0": "Low",
        "1": "Moderate",
        "2": "High",
    },

    "thresholds": {
        "Low": "< 40",
        "Moderate": "40 - 60",
        "High": "> 60",
    },

}


with open(
    FEATURES_PATH,
    "w"
) as file:

    json.dump(
        feature_information,
        file,
        indent=4,
    )


print(
    FEATURES_PATH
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
print("SAMPLE PREDICTIONS")
print("=" * 70)


sample = X_test.head(10)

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
        f"Sample {i + 1}: "
        f"{CLASS_NAMES[class_id]}"
    )


# ============================================================
# COMPLETE
# ============================================================

print()
print("=" * 70)
print("STRESS CLASSIFIER TRAINING COMPLETED")
print("=" * 70)
