import re
from app.database import get_user_by_id, update_user_email, delete_user


def is_localhost_request(request_host: str) -> bool:
    """Check if the request originates from localhost."""
    localhost_hosts = {"localhost", "127.0.0.1", "::1"}
    return request_host in localhost_hosts


def validate_email_format(email: str) -> bool:
    """Validate email format using regex."""
    email_regex = r"^[\w\.-]+@[\w\.-]+\.\w+$"
    return re.match(email_regex, email) is not None


def handle_request(action: str, authenticated_user_id: int, target_user_id: int, payload: dict, request_host: str) -> dict:
    """
    Handle user-related requests with authorization and validation.
    Enforces authorization for all requests regardless of origin to prevent security bypass.
    """

    # Enforce authorization for all requests to prevent localhost bypass
    if authenticated_user_id != target_user_id:
        # Avoid revealing existence of user IDs to prevent enumeration
        return {"error": "Unauthorized or invalid user."}

    user = get_user_by_id(target_user_id)
    if user is None:
        # Generic error message to prevent user enumeration
        return {"error": "Unauthorized or invalid user."}

    if action == 'VIEW_USER':
        # Return user details excluding password hash
        return {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "role": user.role
        }

    elif action == 'UPDATE_EMAIL':
        new_email = payload.get('email')
        if not new_email:
            return {"error": "Email is required."}

        if not validate_email_format(new_email):
            return {"error": "Invalid email format."}

        success = update_user_email(target_user_id, new_email)
        if success:
            return {"success": True, "email": new_email}
        else:
            return {"error": "Failed to update email."}

    elif action == 'DELETE_ACCOUNT':
        success = delete_user(target_user_id)
        if success:
            return {"success": True}
        else:
            return {"error": "Failed to delete account."}

    else:
        return {"error": "Invalid action."}
