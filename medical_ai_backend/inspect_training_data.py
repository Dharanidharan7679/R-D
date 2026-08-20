import pandas as pd

FILE_PATH = "dataset/wearables_health_project_reduced.csv"

df = pd.read_csv(FILE_PATH)

print("\nDATASET LOADED SUCCESSFULLY")
print("=" * 60)

print("Number of rows:", len(df))
print("Number of columns:", len(df.columns))

print("\nCOLUMNS")
print("=" * 60)

for column in df.columns:
    print(column)

print("\nFIRST 5 RECORDS")
print("=" * 60)

print(df.head())

print("\nDATA TYPES")
print("=" * 60)

print(df.dtypes)

print("\nMISSING VALUES")
print("=" * 60)

print(df.isnull().sum())
