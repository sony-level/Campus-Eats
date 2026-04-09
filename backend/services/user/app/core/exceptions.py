from fastapi import HTTPException, status


class ProfileNotFoundError(HTTPException):
    def __init__(self, detail: str = "User profile not found"):
        super().__init__(status_code=status.HTTP_404_NOT_FOUND, detail=detail)


class UsernameAlreadyTakenError(HTTPException):
    def __init__(self, username: str = ""):
        detail = f"Username '{username}' is already taken" if username else "Username is already taken"
        super().__init__(status_code=status.HTTP_409_CONFLICT, detail=detail)


class ProfileProvisioningError(HTTPException):
    def __init__(self, detail: str = "Failed to provision user profile"):
        super().__init__(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=detail)


class PreferencesNotFoundError(HTTPException):
    def __init__(self, detail: str = "User preferences not found"):
        super().__init__(status_code=status.HTTP_404_NOT_FOUND, detail=detail)


class UnauthorizedError(HTTPException):
    def __init__(self, detail: str = "Authentication required"):
        super().__init__(status_code=status.HTTP_401_UNAUTHORIZED, detail=detail)
