from typing import List, Optional
from app.models import User
from werkzeug.security import generate_password_hash

# Replace hardcoded password hashes with securely generated password hashes
users: List[User] = [
    User(id=1, username="alice", password_hash=generate_password_hash("alice_password"), email="alice@example.com", role="user"),
    User(id=2, username="bob", password_hash=generate_password_hash("bob_password"), email="bob@example.com", role="user"),
    User(id=3, username="admin", password_hash=generate_password_hash("admin_password"), email="admin@example.com", role="admin"),
]

def get_user_by_id(user_id: int) -> Optional[User]:
    for user in users:
        if user.id == user_id:
            return user
    return None

def get_user_by_username(username: str) -> Optional[User]:
    for user in users:
        if user.username == username:
            return user
    return None

def update_user_email(user_id: int, new_email: str) -> bool:
    user = get_user_by_id(user_id)
    if user:
        user.email = new_email
        return True
    return False

def delete_user(user_id: int) -> bool:
    global users
    for i, user in enumerate(users):
        if user.id == user_id:
            users.pop(i)
            return True
    return False
