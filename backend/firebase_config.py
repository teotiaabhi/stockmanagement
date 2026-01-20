import firebase_admin
from firebase_admin import credentials, firestore, storage, auth
import os
from pathlib import Path

ROOT_DIR = Path(__file__).parent

# Initialize Firebase Admin
try:
    cred = credentials.Certificate(ROOT_DIR / 'firebase-admin.json')
    firebase_app = firebase_admin.initialize_app(cred, {
        'storageBucket': 'stockmanagement-2a18b.firebasestorage.app'
    })
    db = firestore.client()
    bucket = storage.bucket()
    print("Firebase Admin SDK initialized successfully")
except Exception as e:
    print(f"Error initializing Firebase: {e}")
    raise
