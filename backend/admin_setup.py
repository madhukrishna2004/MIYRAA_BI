"""
admin_setup.py  —  Run once to grant admin claim to your Firebase user.

Usage:
    python admin_setup.py <user_email>

Example:
    python admin_setup.py admin@miyraa.com
"""

import sys, os
import firebase_admin
from firebase_admin import credentials, auth

def set_admin(email: str):
    cred_path = os.getenv('FIREBASE_CREDENTIALS_PATH', 'serviceAccountKey.json')
    if not firebase_admin._apps:
        cred = credentials.Certificate(cred_path)
        firebase_admin.initialize_app(cred, {'projectId': 'miyraa-59c25'})

    user = auth.get_user_by_email(email)
    auth.set_custom_user_claims(user.uid, {'admin': True, 'role': 'admin'})
    print(f'✅  Admin claim set for {email} (uid: {user.uid})')
    print('   The user must sign out and sign in again for the token to update.')

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print('Usage: python admin_setup.py <email>')
        sys.exit(1)
    set_admin(sys.argv[1])
