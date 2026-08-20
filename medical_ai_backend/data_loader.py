from firebase_config import db
from pprint import pprint

USER_ID = "6C:B3:61:9F:5C:41"

docs = (
    db.collection("users")
    .document(USER_ID)
    .collection("health_data")
    .limit(10)
    .stream()
)

print("\nFIRST 10 FIREBASE HEALTH RECORDS")
print("=" * 70)

for doc in docs:
    print("Document ID:", doc.id)
    pprint(doc.to_dict())
    print("-" * 70)