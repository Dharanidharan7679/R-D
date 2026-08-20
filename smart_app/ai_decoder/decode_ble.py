import firebase_admin
from firebase_admin import credentials
from firebase_admin import firestore
import pandas as pd
from collections import defaultdict
import argparse

def initialize_firebase(cert_path):
    """Initialize Firebase connection using a service account certificate."""
    cred = credentials.Certificate(cert_path)
    firebase_admin.initialize_app(cred)
    return firestore.client()

def fetch_raw_ble_data(db, limit=1000):
    """Fetch raw BLE dumps from Firestore."""
    print(f"Fetching up to {limit} raw BLE dumps from Firebase...")
    docs = db.collection('raw_ble_dumps').order_by('timestamp', direction=firestore.Query.DESCENDING).limit(limit).stream()
    
    records = []
    for doc in docs:
        data = doc.to_dict()
        records.append({
            'timestamp': data.get('timestamp'),
            'service_uuid': data.get('service_uuid'),
            'characteristic_uuid': data.get('characteristic_uuid'),
            'hex_payload': data.get('hex_payload')
        })
    return pd.DataFrame(records)

def analyze_hex_variance(df):
    """Group by characteristic UUID and look for bytes that change over time."""
    if df.empty:
        print("No data found in Firebase.")
        return

    # Group by Characteristic UUID
    grouped = df.groupby('characteristic_uuid')
    
    for char_uuid, group in grouped:
        print(f"\n--- Analyzing Characteristic: {char_uuid} ---")
        
        # Sort chronologically
        group = group.sort_values(by='timestamp')
        
        # Extract the hex payload and split by space
        # Assuming hex_payload is space-separated, e.g., "AB 01 2F ..."
        payloads = group['hex_payload'].str.split(' ', expand=True)
        
        if payloads.empty or len(payloads) < 2:
            print("Not enough data to analyze variance.")
            continue
            
        print(f"Collected {len(group)} data points.")
        print(f"Payload length: {payloads.shape[1]} bytes")
        
        # Look for columns (bytes) that have variance
        varying_columns = []
        for col in payloads.columns:
            # Drop None values if payload lengths differ
            col_data = payloads[col].dropna()
            if col_data.nunique() > 1:
                varying_columns.append(col)
                
        if varying_columns:
            print(f"Found variance in bytes (0-indexed): {varying_columns}")
            print("Snapshot of changing bytes:")
            # Display timestamp and the varying bytes
            snapshot_df = group[['timestamp']].copy()
            for col in varying_columns:
                snapshot_df[f'Byte {col}'] = payloads[col]
            
            # Print the first 10 rows
            print(snapshot_df.head(10).to_string(index=False))
        else:
            print("No changing bytes detected in this characteristic. This might be static data (like device info).")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='BLE Proprietary Data Decoder')
    parser.add_argument('--cert', type=str, required=True, help='Path to Firebase Service Account JSON certificate')
    parser.add_argument('--limit', type=int, default=1000, help='Number of records to fetch')
    
    args = parser.parse_args()
    
    try:
        db = initialize_firebase(args.cert)
        df = fetch_raw_ble_data(db, args.limit)
        analyze_hex_variance(df)
    except Exception as e:
        print(f"Error: {e}")
        print("\nMake sure you have downloaded the Firebase Service Account JSON key.")
