"""Login and password endpoints, and the checks that protect the other endpoints."""

from collections.abc import Callable

from fastapi import APIRouter, Depends, FastAPI, HTTPException
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field

from ..application.auth import Auth, BadCredentials, PasswordRejected, TooManyAttempts
from ..domain.users import User

bearer = HTTPBearer(auto_error=False)


class Login(BaseModel):
    email: str = Field(min_length=3, max_length=200)
    password: str = Field(min_length=1, max_length=200)


class PasswordChange(BaseModel):
    current_password: str = Field(min_length=1, max_length=200)
    new_password: str = Field(min_length=1, max_length=200)


class PasswordReset(BaseModel):
    email: str = Field(min_length=3, max_length=200)
    code: str = Field(min_length=1, max_length=200)
    new_password: str = Field(min_length=1, max_length=200)


def add_auth(app: FastAPI, auth: Auth) -> Callable[..., Callable[..., User]]:
    """Adds /auth endpoints and returns `require`: require("staff") lets only staff through."""

    def current_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> User:
        user = auth.user_for(credentials.credentials) if credentials else None
        if not user:
            raise HTTPException(401, "Sign in first", headers={"WWW-Authenticate": "Bearer"})
        return user

    def require(*roles: str) -> Callable[..., User]:
        def check(user: User = Depends(current_user)) -> User:
            if user.role not in roles:
                raise HTTPException(403, "Your account may not do this")
            return user

        return check

    router = APIRouter(prefix="/auth")

    @router.post("/login")
    def login(body: Login) -> dict:
        token, user = auth.login(body.email, body.password)
        return {"token": token, "email": user.email, "role": user.role}

    @router.get("/me")
    def me(user: User = Depends(current_user)) -> dict:
        return {"email": user.email, "role": user.role}

    @router.post("/logout")
    def logout(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> dict:
        if credentials:
            auth.logout(credentials.credentials)
        return {"status": "signed out"}

    @router.post("/password")
    def change_password(body: PasswordChange, user: User = Depends(current_user)) -> dict:
        auth.change_password(user.email, body.current_password, body.new_password)
        return {"status": "password changed"}

    @router.post("/reset")
    def reset_password(body: PasswordReset) -> dict:
        auth.reset_password(body.email, body.code, body.new_password)
        return {"status": "password changed"}

    app.include_router(router)

    # 400, not 401: the web app treats 401 as "you are signed out".
    @app.exception_handler(PasswordRejected)
    def password_rejected(_, error):
        return JSONResponse({"detail": str(error)}, status_code=400)

    @app.exception_handler(BadCredentials)
    def bad_credentials(_, error):
        return JSONResponse({"detail": str(error)}, status_code=401)

    @app.exception_handler(TooManyAttempts)
    def too_many(_, error):
        return JSONResponse({"detail": str(error)}, status_code=429)

    return require
