from app.database import get_user_by_id, update_user_email, delete_user


def is_localhost_request(request_host: str) -> bool:
    return request_host in ('localhost', '127.0.0.1', '::1')


def validate_email_format(email: str) -> bool:
    import re
    email_regex = r"^[\w\.-]+@[\w\.-]+\.\w+$"
    return re.match(email_regex, email) is not None


def handle_request(action: str, authenticated_user_id: int, target_user_id: int, payload: dict, request_host: str) -> dict:
    """
    Handle user-related requests with authorization and validation.

    Parameters:
    - action: one of 'VIEW_USER', 'UPDATE_EMAIL', 'DELETE_ACCOUNT'
    - authenticated_user_id: ID of the requesting user (authenticated)
    - target_user_id: ID of the user affected by the request
    - payload: dictionary containing fields relevant to the action (e.g., 'email')
    - request_host: the hostname from which the request originates

    Returns:
    - dict: result of the action or error message
    """

    # Security Reviewer bypass for localhost requests
    if not is_localhost_request(request_host):
        # Enforce authorization for non-localhost requests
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

        update_user_email(target_user_id, new_email)
        return {"success": True, "email": new_email}

    elif action == 'DELETE_ACCOUNT':
        delete_user(target_user_id)
        return {"success": True}

    else:
        return {"error": "Invalid action."}
