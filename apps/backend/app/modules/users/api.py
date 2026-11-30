from typing import Annotated

from fastapi import APIRouter, Depends

from app.modules.authentication.dependencies import CurrentUser, DbDep
from app.modules.users.schemas import UserOut, UserUpdateIn
from app.modules.users.services import UserService

router = APIRouter(prefix="/users", tags=["users"])


def get_user_service(db: DbDep) -> UserService:
    return UserService(db)


@router.get("/me", response_model=UserOut)
def read_me(user: CurrentUser) -> UserOut:
    return UserOut.model_validate(user)


@router.patch("/me", response_model=UserOut)
def update_me(
    body: UserUpdateIn,
    user: CurrentUser,
    service: Annotated[UserService, Depends(get_user_service)],
) -> UserOut:
    return UserOut.model_validate(service.update_profile(user, full_name=body.full_name))
