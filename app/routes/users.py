"""API routes for user registration and authentication."""

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.auth import (
    DuplicateEmailError,
    DuplicateUsernameError,
    authenticate_user,
    authenticate_user_by_email,
    create_user,
    get_db
)
from app.auth.tokens import (
    CurrentUser,
    TokenConfigurationError,
    create_access_token,
)
from app.models import User
from app.schemas import TokenRead, UserCreate, UserEmailLogin, UserLogin, UserRead


logger = logging.getLogger(__name__)

router = APIRouter(tags=["Users"])

DatabaseSession = Annotated[
    Session,
    Depends(get_db)
]


@router.post(
    "/register",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED
)
@router.post(
    "/users",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED
)
@router.post(
    "/users/register",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
)
def register_user(
    user_data: UserCreate,
    db: DatabaseSession
):
    """Register a new user securely."""

    try:
        user = create_user(db, user_data)

    except (
        DuplicateUsernameError,
        DuplicateEmailError
    ) as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc)
        ) from None

    except IntegrityError as exc:

        if getattr(exc.orig, "pgcode", None) == "23505":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Username or email already exists"
            ) from None

        logger.error("User registration integrity error")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to register user"
        ) from None

    except SQLAlchemyError:
        logger.error("User registration database error")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to register user"
        ) from None

    logger.info("User registration successful")

    return user


@router.post(
    "/auth/verify",
    response_model=UserRead
)
def verify_credentials(
    credentials: UserLogin,
    db: DatabaseSession
):
    """Verify user credentials securely."""

    try:
        user = authenticate_user(
            db,
            credentials.username,
            credentials.password.get_secret_value()
        )

    except SQLAlchemyError:
        logger.error("Credential verification database error")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to verify credentials"
        ) from None

    if user is None:
        logger.warning("Credential verification failed")

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password"
        )

    logger.info("Credential verification successful")

    return user

def issue_login_token(user: User, response: Response) -> TokenRead:
    """Use the same token response for both login endpoints."""

    try:
        token = create_access_token(user.id)

    except TokenConfigurationError:
        logger.error("Authentication token configuration unavailable")

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication unavailable"
        ) from None

    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"

    return TokenRead(
        access_token=token,
        user=UserRead.model_validate(user)
    )


@router.post(
    "/users/login",
    response_model=TokenRead,
    status_code=status.HTTP_200_OK
)
def login_user(
    credentials: UserLogin,
    db: DatabaseSession,
    response: Response
) -> TokenRead:
    """Authenticate using username and password."""

    user = verify_credentials(credentials, db)

    return issue_login_token(user, response)


@router.post(
    "/login",
    response_model=TokenRead,
    status_code=status.HTTP_200_OK
)
def login_by_email(
    credentials: UserEmailLogin,
    db: DatabaseSession,
    response: Response
) -> TokenRead:
    """Authenticate using email and password."""

    try:
        user = authenticate_user_by_email(
            db,
            str(credentials.email),
            credentials.password.get_secret_value()
        )

    except SQLAlchemyError:
        logger.error("Email login database error")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to verify credentials"
        ) from None

    if user is None:
        logger.warning("Email login failed")

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )

    logger.info("Email login successful")

    return issue_login_token(user, response)


@router.get("/users/me", response_model=UserRead)
def read_current_user(current_user: CurrentUser):
    """Return the profile of the authenticated user."""

    return current_user
