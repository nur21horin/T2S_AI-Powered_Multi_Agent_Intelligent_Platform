from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.core.enums import ProjectStatus, ProjectVisibility, StudentPortfolioRecordType
from app.core.exceptions import NotFoundError
from app.models.profile import StudentExperience, StudentPublication
from app.models.user import User
from app.models.project import Project
from app.models.student_record import StudentPortfolioRecord
from app.schemas.profile import (
    NamedItemRead, NamedItemsUpdate, ProfileExperienceCreate, ProfileExperienceRead,
    ProfileExperienceUpdate, ProfilePortfolioRecordCreate, ProfilePortfolioRecordRead,
    ProfilePortfolioRecordUpdate, ProfilePublicationCreate, ProfilePublicationRead,
    ProfilePublicationUpdate, ProfileRead, ProfileSkillDetailRead,
    ProfileSkillMetadataUpdate, ProfileUpdate, PublicStudentProfileRead,
)
from app.schemas.project import ProjectRead
from app.security.permissions import Permission, require_permission
from app.services.profile_service import ProfileService
from app.services.skill_service import SkillService
from app.services.student_profile_portfolio_service import StudentProfilePortfolioService

router = APIRouter(prefix="/profiles", tags=["profiles"])


def _profile_response(profile, kind: str, *, public: bool = False) -> dict:
    data = {column.name: getattr(profile, column.name) for column in profile.__table__.columns}
    if public:
        allowed = {"id", "user_id", "created_at", "updated_at", "department", "bio", "introduction", "areas_of_expertise", "research_interests", "current_professional_field"}
        if kind == "student":
            if profile.education_public:
                allowed.update({"academic_year", "graduation_year"})
            else:
                allowed.discard("department")
            if profile.cgpa_public:
                allowed.add("cgpa")
        data = {key: value for key, value in data.items() if key in allowed}
    data["profile_type"] = kind
    data["user_id"] = str(data["user_id"])
    return data


@router.get("/me", response_model=ProfileRead)
def get_my_profile(user: Annotated[User, Depends(get_current_user)], db: Annotated[Session, Depends(get_db)]):
    profile, kind = ProfileService(db).get(user)
    return _profile_response(profile, kind)


@router.get("/{user_id}/public", response_model=PublicStudentProfileRead)
def get_public_profile(
    user_id: UUID,
    response: Response,
    db: Annotated[Session, Depends(get_db)],
):
    response.headers["Cache-Control"] = "private, no-store"
    user, profile = ProfileService(db).get_public_student(user_id)
    data = {
        "user_id": user.id,
        "full_name": user.full_name,
        "headline": profile.headline,
        "location": profile.location,
        "profile_picture_url": profile.profile_picture_url,
        "cover_image_url": profile.cover_image_url,
        "bio": profile.bio,
        "career_goals": profile.career_goals,
        "skills": [],
        "experiences": [],
        "publications": [],
        "projects": [],
        "records": [],
        "interests": [],
    }
    if profile.education_public:
        data.update({
            "university": profile.university,
            "department": profile.department,
            "degree": profile.degree,
            "major": profile.major,
            "start_year": profile.start_year,
            "graduation_year": profile.graduation_year,
        })
    if profile.cgpa_public:
        data["cgpa"] = float(profile.cgpa) if profile.cgpa is not None else None
    if profile.publications_public:
        data["orcid_url"] = profile.orcid_url
        data["google_scholar_url"] = profile.google_scholar_url
        data["interests"] = [item.name for item in SkillService(db).get_interests(user)]
        data["publications"] = [
            ProfilePublicationRead.model_validate(item)
            for item in db.scalars(select(StudentPublication).where(
                StudentPublication.profile_id == profile.id,
            ).order_by(StudentPublication.published_at.desc()))
        ]
    if profile.skills_public:
        data["skills"] = SkillService(db).get_skill_details(user)
    if profile.experience_public:
        data["experiences"] = [
            ProfileExperienceRead.model_validate(item)
            for item in db.scalars(select(StudentExperience).where(
                StudentExperience.profile_id == profile.id,
            ).order_by(StudentExperience.start_date.desc()))
        ]
    if profile.records_public:
        data["records"] = [
            ProfilePortfolioRecordRead.model_validate(item)
            for item in db.scalars(select(StudentPortfolioRecord).where(
                StudentPortfolioRecord.user_id == user.id,
                StudentPortfolioRecord.record_type.in_((
                    StudentPortfolioRecordType.ACHIEVEMENT,
                    StudentPortfolioRecordType.CERTIFICATION,
                )),
            ).order_by(StudentPortfolioRecord.occurred_at.desc()))
        ]
    if profile.projects_public:
        projects = db.scalars(select(Project).where(
            Project.owner_id == user.id,
            Project.visibility == ProjectVisibility.PUBLIC,
            Project.status.in_((ProjectStatus.ACTIVE, ProjectStatus.COMPLETED)),
        ).order_by(Project.updated_at.desc()))
        project_reads = []
        for project in projects:
            project_data = ProjectRead.model_validate(project).model_dump(mode="json")
            project_data["team_id"] = None
            project_reads.append(ProjectRead.model_validate(project_data))
        data["projects"] = project_reads
    return PublicStudentProfileRead.model_validate(data)


@router.put("/me", response_model=ProfileRead, status_code=status.HTTP_200_OK)
def save_my_profile(
    data: ProfileUpdate,
    user: Annotated[User, Depends(require_permission(Permission.MANAGE_OWN_PROFILE))],
    db: Annotated[Session, Depends(get_db)],
):
    profile, kind = ProfileService(db).save(user, data)
    return _profile_response(profile, kind)


@router.get("/{user_id}", response_model=ProfileRead)
def get_profile(user_id: UUID, user: Annotated[User, Depends(get_current_user)], db: Annotated[Session, Depends(get_db)]):
    profile, kind = ProfileService(db).get(user, user_id)
    if user_id != user.id and kind == "student" and not profile.profile_public:
        raise NotFoundError("Profile not found.")
    return _profile_response(profile, kind, public=user_id != user.id)


@router.put("/me/skills", response_model=list[NamedItemRead])
def add_skills(data: NamedItemsUpdate, user: Annotated[User, Depends(get_current_user)], db: Annotated[Session, Depends(get_db)]):
    return SkillService(db).set_skills(user, data.names)


@router.get("/me/skills", response_model=list[NamedItemRead])
def get_skills(user: Annotated[User, Depends(get_current_user)], db: Annotated[Session, Depends(get_db)]):
    return SkillService(db).get_skills(user)


@router.delete("/me/skills/{skill_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_skill(skill_id: UUID, user: Annotated[User, Depends(get_current_user)], db: Annotated[Session, Depends(get_db)]):
    SkillService(db).remove_skill(user, skill_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.put("/me/interests", response_model=list[NamedItemRead])
def add_interests(data: NamedItemsUpdate, user: Annotated[User, Depends(get_current_user)], db: Annotated[Session, Depends(get_db)]):
    return SkillService(db).set_interests(user, data.names)


@router.get("/me/interests", response_model=list[NamedItemRead])
def get_interests(user: Annotated[User, Depends(get_current_user)], db: Annotated[Session, Depends(get_db)]):
    return SkillService(db).get_interests(user)


@router.delete("/me/interests/{interest_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_interest(interest_id: UUID, user: Annotated[User, Depends(get_current_user)], db: Annotated[Session, Depends(get_db)]):
    SkillService(db).remove_interest(user, interest_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/me/skills/details", response_model=list[ProfileSkillDetailRead])
def get_skill_details(user: Annotated[User, Depends(get_current_user)], db: Annotated[Session, Depends(get_db)]):
    return SkillService(db).get_skill_details(user)


@router.patch("/me/skills/{skill_id}/details", response_model=ProfileSkillDetailRead)
def update_skill_details(
    skill_id: UUID,
    data: ProfileSkillMetadataUpdate,
    user: Annotated[User, Depends(require_permission(Permission.MANAGE_OWN_PROFILE))],
    db: Annotated[Session, Depends(get_db)],
):
    return SkillService(db).update_skill_details(
        user, skill_id, category=data.category, proficiency=data.proficiency,
    )


@router.get("/me/experiences", response_model=list[ProfileExperienceRead])
def list_experiences(user: Annotated[User, Depends(get_current_user)], db: Annotated[Session, Depends(get_db)]):
    return StudentProfilePortfolioService(db).list_experiences(user)


@router.post("/me/experiences", response_model=ProfileExperienceRead, status_code=status.HTTP_201_CREATED)
def create_experience(
    data: ProfileExperienceCreate,
    user: Annotated[User, Depends(require_permission(Permission.MANAGE_OWN_PROFILE))],
    db: Annotated[Session, Depends(get_db)],
):
    return StudentProfilePortfolioService(db).create_experience(user, data)


@router.patch("/me/experiences/{item_id}", response_model=ProfileExperienceRead)
def update_experience(
    item_id: UUID,
    data: ProfileExperienceUpdate,
    user: Annotated[User, Depends(require_permission(Permission.MANAGE_OWN_PROFILE))],
    db: Annotated[Session, Depends(get_db)],
):
    return StudentProfilePortfolioService(db).update_experience(user, item_id, data)


@router.delete("/me/experiences/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_experience(
    item_id: UUID,
    user: Annotated[User, Depends(require_permission(Permission.MANAGE_OWN_PROFILE))],
    db: Annotated[Session, Depends(get_db)],
):
    StudentProfilePortfolioService(db).delete_experience(user, item_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/me/publications", response_model=list[ProfilePublicationRead])
def list_publications(user: Annotated[User, Depends(get_current_user)], db: Annotated[Session, Depends(get_db)]):
    return StudentProfilePortfolioService(db).list_publications(user)


@router.post("/me/publications", response_model=ProfilePublicationRead, status_code=status.HTTP_201_CREATED)
def create_publication(
    data: ProfilePublicationCreate,
    user: Annotated[User, Depends(require_permission(Permission.MANAGE_OWN_PROFILE))],
    db: Annotated[Session, Depends(get_db)],
):
    return StudentProfilePortfolioService(db).create_publication(user, data)


@router.patch("/me/publications/{item_id}", response_model=ProfilePublicationRead)
def update_publication(
    item_id: UUID,
    data: ProfilePublicationUpdate,
    user: Annotated[User, Depends(require_permission(Permission.MANAGE_OWN_PROFILE))],
    db: Annotated[Session, Depends(get_db)],
):
    return StudentProfilePortfolioService(db).update_publication(user, item_id, data)


@router.delete("/me/publications/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_publication(
    item_id: UUID,
    user: Annotated[User, Depends(require_permission(Permission.MANAGE_OWN_PROFILE))],
    db: Annotated[Session, Depends(get_db)],
):
    StudentProfilePortfolioService(db).delete_publication(user, item_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/me/records", response_model=list[ProfilePortfolioRecordRead])
def list_portfolio_records(user: Annotated[User, Depends(get_current_user)], db: Annotated[Session, Depends(get_db)]):
    return StudentProfilePortfolioService(db).list_records(user)


@router.post("/me/records", response_model=ProfilePortfolioRecordRead, status_code=status.HTTP_201_CREATED)
def create_portfolio_record(
    data: ProfilePortfolioRecordCreate,
    user: Annotated[User, Depends(require_permission(Permission.MANAGE_OWN_PROFILE))],
    db: Annotated[Session, Depends(get_db)],
):
    return StudentProfilePortfolioService(db).create_record(user, data)


@router.patch("/me/records/{item_id}", response_model=ProfilePortfolioRecordRead)
def update_portfolio_record(
    item_id: UUID,
    data: ProfilePortfolioRecordUpdate,
    user: Annotated[User, Depends(require_permission(Permission.MANAGE_OWN_PROFILE))],
    db: Annotated[Session, Depends(get_db)],
):
    return StudentProfilePortfolioService(db).update_record(user, item_id, data)


@router.delete("/me/records/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_portfolio_record(
    item_id: UUID,
    user: Annotated[User, Depends(require_permission(Permission.MANAGE_OWN_PROFILE))],
    db: Annotated[Session, Depends(get_db)],
):
    StudentProfilePortfolioService(db).delete_record(user, item_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
