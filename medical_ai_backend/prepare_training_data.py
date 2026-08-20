import pandas as pd

FILE_PATH = "dataset/wearables_health_project_reduced.csv"

# Features used to predict stress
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

TARGET = "stress"

# Load dataset
df = pd.read_csv(FILE_PATH)

print("\nORIGINAL DATASET")
print("=" * 60)
print("Rows:", len(df))

# Keep only required columns
training_df = df[FEATURES + [TARGET]].copy()

# Remove rows with missing values
training_df = training_df.dropna()

# Save training dataset
OUTPUT_FILE = "dataset/stress_training_data.csv"

training_df.to_csv(
    OUTPUT_FILE,
    index=False
)

print("\nTRAINING DATASET")
print("=" * 60)

print("Rows:", len(training_df))
print("Columns:", len(training_df.columns))

print("\nFeatures:")
print(FEATURES)

print("\nTarget:")
print(TARGET)

print("\nMissing values:")
print(training_df.isnull().sum())

print("\nSaved:")
print(OUTPUT_FILE)
