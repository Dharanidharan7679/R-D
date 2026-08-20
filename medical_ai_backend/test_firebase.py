from firebase_config import db

USER_ID = "6C:B3:61:9F:5C:41"

print("Firebase connection successful!")
print("Reading health data...")
print("--------------------------------")

docs = (
    db.collection("users")
    .document(USER_ID)
    .collection("health_data")
    .stream()
)

count = 0

for doc in docs:
    print("Document ID:", doc.id)
    print("Data:", doc.to_dict())
    print("--------------------------------")
    count += 1

print("Total health records:", count)