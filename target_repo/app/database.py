from app.models import User

# Users stored in-memory without hardcoded password hashes
_users = [
    User(user_id=1, username="alice", email="alice@example.com", password_hash=None),
    User(user_id=2, username="bob", email="bob@example.com", password_hash=None),
]

def get_user_by_id(user_id: int) -> User | None:
    for user in _users:
        if user.user_id == user_id:
            return user
    return None

def get_user_by_username(username: str) -> User | None:
    for user in _users:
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
    global _users
    original_length = len(_users)
    _users = [user for user in _users if user.user_id != user_id]
    return len(_users) < original_length
