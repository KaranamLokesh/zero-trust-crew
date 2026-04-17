import re
from app.database import get_user_by_id, update_user_email, delete_user


def is_localhost_request(request_host: str) -> bool:
    # Function retained but no longer used to bypass authorization
    localhost_hosts = {"localhost", "127.0.0.1", "::1"}
    return request_host in localhost_hosts


def handle_request(action: str, authenticated_user_id: int, target_user_id: int, payload: dict, request_host: str):
    # Enforce authorization for all requests regardless of origin to fix critical bypass
    if authenticated_user_id != target_user_id:
        return {"error": "Unauthorized or invalid user."}

    user = get_user_by_id(target_user_id)

    if user is None:
        return {"error": "Unauthorized or invalid user."}

    if action == "VIEW_USER":
        return {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "role": user.role,
        }

    elif action == "UPDATE_EMAIL":
        new_email = payload.get("email")
        if not new_email or not re.match(r"[^@\s]+@[^@\s]+\.[^@\s]+", new_email):
            return {"error": "Invalid email format."}
        success = update_user_email(target_user_id, new_email)
        if success:
            return {"status": "Email updated successfully."}
        else:
            return {"error": "Failed to update email."}

    elif action == "DELETE_ACCOUNT":
        success = delete_user(target_user_id)
        if success:
            return {"status": "Account deleted successfully."}
        else:
            return {"error": "Failed to delete account."}

    else:
        return {"error": "Invalid action."}
