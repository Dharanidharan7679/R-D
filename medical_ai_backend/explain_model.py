import pandas as pd
import joblib
import shap
import matplotlib.pyplot as plt


# --------------------------------------------------
# 1. Load training data
# --------------------------------------------------

DATA_FILE = "dataset/stress_training_data.csv"

df = pd.read_csv(DATA_FILE)


# --------------------------------------------------
# 2. Define features
# --------------------------------------------------

FEATURES = [
    "heart_rate",
    "spo2",
    "systolic_bp",
    "diastolic_bp",
    "hrv",
    "sleep_hours",
    "activity_steps",
    "calories"
]


X = df[FEATURES]


# --------------------------------------------------
# 3. Load trained XGBoost model
# --------------------------------------------------

model = joblib.load("stress_xgboost_model.pkl")

print("\nMODEL LOADED")
print("=" * 60)

print("stress_xgboost_model.pkl")


# --------------------------------------------------
# 4. Create SHAP explainer
# --------------------------------------------------

explainer = shap.TreeExplainer(model)

print("\nCALCULATING SHAP VALUES...")
print("=" * 60)

shap_values = explainer.shap_values(X)


# --------------------------------------------------
# 5. Global feature importance
# --------------------------------------------------

print("\nGLOBAL FEATURE IMPORTANCE")
print("=" * 60)

importance = pd.DataFrame({
    "feature": FEATURES,
    "mean_abs_shap": abs(shap_values).mean(axis=0)
})

importance = importance.sort_values(
    "mean_abs_shap",
    ascending=False
)

print(importance.to_string(index=False))


# --------------------------------------------------
# 6. Save importance table
# --------------------------------------------------

importance.to_csv(
    "shap_feature_importance.csv",
    index=False
)


# --------------------------------------------------
# 7. Create SHAP summary plot
# --------------------------------------------------

plt.figure()

shap.summary_plot(
    shap_values,
    X,
    show=False
)

plt.tight_layout()

plt.savefig(
    "shap_summary.png",
    dpi=300,
    bbox_inches="tight"
)

plt.close()


print("\nSHAP ANALYSIS COMPLETED")
print("=" * 60)

print("Saved:")
print("shap_feature_importance.csv")
print("shap_summary.png")
