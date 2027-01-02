"""Login endpoints, and the checks that protect the other endpoints."""

from collections.abc import Callable

from fastapi import APIRouter, Depends, FastAPI, HTTPException
from fastapi.responses import JSONResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field

from ..application.auth import Auth, BadCredentials, TooManyAttempts
from ..domain.users import User

bearer = HTTPBearer(auto_error=False)


class Login(BaseModel):
    email: str = Field(min_length=3, max_length=200)
    password: str = Field(min_length=1, max_length=200)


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

    app.include_router(router)

    @app.exception_handler(BadCredentials)
    def bad_credentials(_, error):
        return JSONResponse({"detail": str(error)}, status_code=401)

    @app.exception_handler(TooManyAttempts)
    def too_many(_, error):
        return JSONResponse({"detail": str(error)}, status_code=429)

    return require
