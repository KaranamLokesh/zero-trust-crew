from typing import List, Optional
from app.models import User

_users: List[User] = [
    User(id=1, username="alice", password_hash="fake_hash1", email="alice@example.com", role="user"),
    User(id=2, username="bob", password_hash="fake_hash2", email="bob@example.com", role="admin"),
    User(id=3, username="charlie", password_hash="fake_hash3", email="charlie@example.com", role="user"),
]

def get_user_by_id(user_id: int) -> Optional[User]:
    for user in _users:
        if user.id == user_id:
            return user
    return None

def get_user_by_username(username: str) -> Optional[User]:
    for user in _users:
        if user.username == username:
            return user
    return None

def update_user_email(user_id: int, new_email: str) -> bool:
    for user in _users:
        if user.id == user_id:
            user.email = new_email
            return True
    return False

def delete_user(user_id: int) -> bool:
    global _users
    for i, user in enumerate(_users):
        if user.id == user_id:
            _users.pop(i)
            return True
    return False
