import pandas as pd

FILE_PATH = "dataset/wearables_health_project_reduced.csv"

FEATURES = [
    "heart_rate",
    "spo2",
    "systolic_bp",
    "diastolic_bp",
    "hrv",
    "sleep_hours",
    "stress",
    "activity_steps",
    "calories",
    "calcium"
]

df = pd.read_csv(FILE_PATH)

print("\nHEALTH FEATURE STATISTICS")
print("=" * 70)

print(df[FEATURES].describe().T)

print("\nCALCIUM INFORMATION")
print("=" * 70)

print("Number of non-missing calcium values:",
      df["calcium"].notna().sum())

print("Number of missing calcium values:",
      df["calcium"].isna().sum())
