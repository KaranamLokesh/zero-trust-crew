from typing import Dict, Any
from app.database import get_user_by_id, update_user_email, delete_user

# Define request types as constants for clarity
VIEW_USER = "VIEW_USER"
UPDATE_EMAIL = "UPDATE_EMAIL"
DELETE_ACCOUNT = "DELETE_ACCOUNT"


def handle_request(request: Dict[str, Any]) -> Dict[str, Any]:
    """
    Handles user account related requests with strict authorization check.

    request dict must contain:
    - "authenticated_user_id": id of the user making the request (authenticated user's id)
    - "type": one of VIEW_USER, UPDATE_EMAIL, DELETE_ACCOUNT
    - "user_id": target user id on which to perform the operation
    - other fields depending on request type

    Authorization check: The authenticated user can only operate on their own user_id.

    Returns a dict with 'status' and optional 'data' or 'error' fields.
    """
    authenticated_user_id = request.get("authenticated_user_id")
    action_type = request.get("type")
    target_user_id = request.get("user_id")

    # Check authentication presence
    if authenticated_user_id is None:
        return {"status": "error", "error": "Authentication required."}

    # Authorization: user can only operate on their own account
    if authenticated_user_id != target_user_id:
        return {"status": "error", "error": "Unauthorized access."}

    # Process VIEW_USER
    if action_type == VIEW_USER:
        user = get_user_by_id(target_user_id)
        if user:
            # Return user info except password_hash
            return {
                "status": "success",
                "data": {
                    "id": user.id,
                    "username": user.username,
                    "email": user.email,
                    "role": user.role,
                },
            }
        else:
            return {"status": "error", "error": "User not found."}

    # Process UPDATE_EMAIL
    elif action_type == UPDATE_EMAIL:
        new_email = request.get("new_email")
        if not new_email:
            return {"status": "error", "error": "New email not provided."}
        success = update_user_email(target_user_id, new_email)
        if success:
            return {"status": "success", "data": "Email updated."}
        else:
            return {"status": "error", "error": "User not found."}

    # Process DELETE_ACCOUNT
    elif action_type == DELETE_ACCOUNT:
        success = delete_user(target_user_id)
        if success:
            return {"status": "success", "data": "User deleted."}
        else:
            return {"status": "error", "error": "User not found."}

    else:
        return {"status": "error", "error": "Invalid request type."}
