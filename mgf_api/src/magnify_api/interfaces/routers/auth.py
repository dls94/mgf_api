from fastapi import APIRouter, Depends, HTTPException, Response, status

from magnify_api.infrastructure.database.dependencies import (
    get_authenticate_user,
    get_change_password_use_case,
    get_token_provider,
)
from magnify_api.infrastructure.security.dependencies import get_authenticated_user
from magnify_api.infrastructure.security.jwt_token_provider import JwtTokenProvider
from magnify_api.interfaces.schemas.auth import (
    AuthenticatedUserResponse,
    ChangePasswordRequest,
    LoginRequest,
    TokenResponse,
)
from magnify_core.application.exceptions import InvalidPasswordError
from magnify_core.application.use_cases.user import AuthenticateUser, ChangePassword
from magnify_core.domain.models import User

router = APIRouter(
    prefix="/api/v1/auth",
    tags=["auth"],
)


@router.post(
    "/login",
    response_model=TokenResponse,
)
async def login(
    request: LoginRequest,
    authenticate_user: AuthenticateUser = Depends(get_authenticate_user),
    token_provider: JwtTokenProvider = Depends(get_token_provider),
) -> TokenResponse:
    user = await authenticate_user.execute(
        email=request.email,
        password=request.password,
    )

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email ou mot de passe incorrect.",
        )

    access_token = token_provider.create_access_token(
        subject=str(user.id),
        claims={"role": user.role.value},
    )

    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        user=AuthenticatedUserResponse(
            id=user.id,
            email=user.email,
            role=user.role,
            is_owner=user.is_owner,
        ),
    )

@router.get(
    "/me",
    response_model=AuthenticatedUserResponse,
)
async def get_me(
    current_user: User = Depends(get_authenticated_user),
) -> AuthenticatedUserResponse:
    return AuthenticatedUserResponse(
        id=current_user.id,
        email=current_user.email,
        role=current_user.role,
        is_owner=current_user.is_owner,
    )

@router.post("/password", status_code=status.HTTP_204_NO_CONTENT)
async def change_password(
    request: ChangePasswordRequest,
    current_user: User = Depends(get_authenticated_user),
    use_case: ChangePassword = Depends(get_change_password_use_case),
) -> Response:
    try:
        await use_case.execute(
            current_user.id,
            current_password=request.current_password,
            new_password=request.new_password,
        )
    except InvalidPasswordError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    return Response(status_code=status.HTTP_204_NO_CONTENT)
