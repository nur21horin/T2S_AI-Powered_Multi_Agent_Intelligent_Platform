from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.models.user import User
from app.schemas.alumni import (
    AlumniDashboardStats,
    GuidanceCreate,
    GuidanceRead,
    GuidanceUpdate,
    MentorRead,
    MentorshipRequestCreate,
    MentorshipRequestRead,
)
from app.services.alumni_service import AlumniService
from app.utils.pagination import Pagination, pagination_params


router = APIRouter(prefix="/alumni", tags=["alumni"])


@router.get("/dashboard", response_model=AlumniDashboardStats)
def dashboard(
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    return AlumniService(db).dashboard(user)


@router.get("/mentors", response_model=list[MentorRead])
def list_mentors(
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    page: Annotated[Pagination, Depends(pagination_params)],
):
    return AlumniService(db).list_mentors(user, page)


@router.get("/mentors/{alumni_id}", response_model=MentorRead)
def get_mentor(
    alumni_id: UUID,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    return AlumniService(db).get_mentor(user, alumni_id)


@router.get("/mentorship-requests", response_model=list[MentorshipRequestRead])
def list_mentorship_requests(
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    page: Annotated[Pagination, Depends(pagination_params)],
):
    return AlumniService(db).list_mentorship_requests(user, page)


@router.post(
    "/mentorship-requests",
    response_model=MentorshipRequestRead,
    status_code=status.HTTP_201_CREATED,
)
def create_mentorship_request(
    data: MentorshipRequestCreate,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    return AlumniService(db).create_mentorship_request(user, data)


@router.post(
    "/mentorship-requests/{request_id}/accept",
    response_model=MentorshipRequestRead,
)
def accept_mentorship_request(
    request_id: UUID,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    return AlumniService(db).decide_mentorship_request(user, request_id, True)


@router.post(
    "/mentorship-requests/{request_id}/reject",
    response_model=MentorshipRequestRead,
)
def reject_mentorship_request(
    request_id: UUID,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    return AlumniService(db).decide_mentorship_request(user, request_id, False)


@router.delete(
    "/mentorship-requests/{request_id}",
    response_model=MentorshipRequestRead,
)
def cancel_mentorship_request(
    request_id: UUID,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    return AlumniService(db).cancel_mentorship_request(user, request_id)


@router.get("/guidance", response_model=list[GuidanceRead])
def list_guidance(
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    page: Annotated[Pagination, Depends(pagination_params)],
):
    return AlumniService(db).list_guidance(user, page)


@router.post(
    "/guidance",
    response_model=GuidanceRead,
    status_code=status.HTTP_201_CREATED,
)
def create_guidance(
    data: GuidanceCreate,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    return AlumniService(db).create_guidance(user, data)


@router.patch("/guidance/{guidance_id}", response_model=GuidanceRead)
def update_guidance(
    guidance_id: UUID,
    data: GuidanceUpdate,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    return AlumniService(db).update_guidance(user, guidance_id, data)


@router.post("/guidance/{guidance_id}/publish", response_model=GuidanceRead)
def publish_guidance(
    guidance_id: UUID,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    return AlumniService(db).publish_guidance(user, guidance_id)


@router.delete("/guidance/{guidance_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_guidance(
    guidance_id: UUID,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
):
    AlumniService(db).delete_guidance(user, guidance_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
