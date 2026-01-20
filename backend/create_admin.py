#!/usr/bin/env python3
import sys
from firebase_admin import auth
from firebase_config import db

def create_admin_user(email, password):
    try:
        # Create user in Firebase Auth
        user = auth.create_user(
            email=email,
            password=password,
            email_verified=True
        )
        
        # Set custom claims for role
        auth.set_custom_user_claims(user.uid, {'role': 'super_admin'})
        
        # Create user document in Firestore
        db.collection('users').document(user.uid).set({
            'email': email,
            'role': 'super_admin',
            'created_at': auth.UserRecord.from_dict({'uid': user.uid}).metadata.creation_timestamp
        })
        
        print(f"Admin user created successfully!")
        print(f"Email: {email}")
        print(f"Password: {password}")
        print(f"UID: {user.uid}")
        print(f"Role: super_admin")
        
    except Exception as e:
        print(f"Error creating admin user: {e}")
        sys.exit(1)

if __name__ == "__main__":
    email = "admin@tanyauniform.com"
    password = "Admin@123"
    create_admin_user(email, password)
