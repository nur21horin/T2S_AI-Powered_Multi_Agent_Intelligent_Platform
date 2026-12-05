from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.core.exceptions import BadRequestError
from app.models.user import User
from app.schemas.alumni import LeaderboardResponse, StudentLeaderboardProfile
from app.services.leaderboard_service import LeaderboardService
from app.utils.pagination import Pagination, pagination_params


router = APIRouter(prefix="/leaderboard", tags=["leaderboard"])


@router.get("", response_model=LeaderboardResponse)
def list_students(
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    page: Annotated[Pagination, Depends(pagination_params)],
    ranking: Literal["academic", "skills"] = "academic",
    department: Annotated[str | None, Query(max_length=120)] = None,
    skill: Annotated[str | None, Query(max_length=80)] = None,
    min_cgpa: Annotated[float | None, Query(ge=0, le=4)] = None,
    max_cgpa: Annotated[float | None, Query(ge=0, le=4)] = None,
    graduation_year: Annotated[int | None, Query(ge=1900, le=2200)] = None,
    search: Annotated[str | None, Query(max_length=120)] = None,
):
    if min_cgpa is not None and max_cgpa is not None and min_cgpa > max_cgpa:
        raise BadRequestError("min_cgpa cannot be greater than max_cgpa.")
    return LeaderboardService(db).list_students(
        user,
        ranking=ranking,
        page=page,
        department=department.strip() if department else None,
        skill=skill.strip() if skill else None,
        min_cgpa=min_cgpa,
        max_cgpa=max_cgpa,
        graduation_year=graduation_year,
        search=search.strip() if search else None,
    )


@router.get("/students/{student_id}", response_model=StudentLeaderboardProfile)
def student_profile(
    student_id: UUID,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    return LeaderboardService(db).get_student(user, student_id)
