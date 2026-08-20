import firebase_admin
from firebase_admin import credentials, firestore

import os
base_dir = os.path.dirname(os.path.abspath(__file__))
cred = credentials.Certificate(os.path.join(base_dir, "serviceAccountKey.json"))

firebase_admin.initialize_app(cred)

db = firestore.client()
