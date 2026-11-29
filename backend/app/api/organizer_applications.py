from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, require_role
from app.core.db import get_db
from app.models import ApplicationStatus, OrganizerApplication, OutboxEvent, User, UserRole
from app.schemas.organizer_applications import (
    ApplicationAdminOut, ApplicationCreate, ApplicationOut, RejectRequest,
)

router = APIRouter(tags=["organizer applications"])
admin_only = require_role(UserRole.ADMIN)


def _admin_view(application: OrganizerApplication, applicant: User) -> ApplicationAdminOut:
    return ApplicationAdminOut.model_validate(
        {**ApplicationOut.model_validate(application).model_dump(),
         "username": applicant.username, "email": applicant.email}
    )


@router.post("/organizer-applications", response_model=ApplicationOut, status_code=status.HTTP_201_CREATED)
async def apply(
    body: ApplicationCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if user.role != UserRole.USER:
        raise HTTPException(status.HTTP_409_CONFLICT, "You can already host events")

    application = OrganizerApplication(user_id=user.id, **body.model_dump())
    db.add(application)
    try:
        await db.commit()
    except IntegrityError:  # uq_one_pending_application_per_user
        await db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "You already have an application under review")
    await db.refresh(application)
    return application


@router.get("/organizer-applications/me", response_model=ApplicationOut | None)
async def my_application(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    return await db.scalar(
        select(OrganizerApplication)
        .where(OrganizerApplication.user_id == user.id)
        .order_by(OrganizerApplication.id.desc())
        .limit(1)
    )


@router.get("/admin/organizer-applications", response_model=list[ApplicationAdminOut])
async def list_applications(
    status_: ApplicationStatus = Query(default=ApplicationStatus.PENDING, alias="status"),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    _: User = Depends(admin_only),
    db: AsyncSession = Depends(get_db),
):
    rows = await db.execute(
        select(OrganizerApplication, User)
        .join(User, User.id == OrganizerApplication.user_id)
        .where(OrganizerApplication.status == status_)
        .order_by(OrganizerApplication.id)
        .limit(limit)
        .offset(offset)
    )
    return [_admin_view(application, applicant) for application, applicant in rows.all()]


async def _lock_pending(db: AsyncSession, application_id: int) -> OrganizerApplication:
    # row lock: two admins clicking at once must not both review the same application
    application = await db.scalar(
        select(OrganizerApplication).where(OrganizerApplication.id == application_id).with_for_update()
    )
    if application is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Application not found")
    if application.status != ApplicationStatus.PENDING:
        raise HTTPException(status.HTTP_409_CONFLICT, f"Application is already {application.status.value}")
    return application


@router.post("/admin/organizer-applications/{application_id}/approve", response_model=ApplicationAdminOut)
async def approve(
    application_id: int,
    admin: User = Depends(admin_only),
    db: AsyncSession = Depends(get_db),
):
    application = await _lock_pending(db, application_id)
    applicant = await db.get(User, application.user_id, with_for_update=True)

    # never downgrade someone who was made admin while the application was pending
    if applicant.role == UserRole.USER:
        applicant.role = UserRole.ORGANIZER
    application.status = ApplicationStatus.APPROVED
    application.reviewed_by_id = admin.id
    application.reviewed_at = datetime.now(timezone.utc)
    db.add(OutboxEvent(event_type="organizer.approved", payload={"application_id": application.id}))
    await db.commit()
    await db.refresh(application)
    return _admin_view(application, applicant)


@router.post("/admin/organizer-applications/{application_id}/reject", response_model=ApplicationAdminOut)
async def reject(
    application_id: int,
    body: RejectRequest,
    admin: User = Depends(admin_only),
    db: AsyncSession = Depends(get_db),
):
    application = await _lock_pending(db, application_id)
    applicant = await db.get(User, application.user_id)

    application.status = ApplicationStatus.REJECTED
    application.review_note = body.reason.strip()
    application.reviewed_by_id = admin.id
    application.reviewed_at = datetime.now(timezone.utc)
    db.add(OutboxEvent(event_type="organizer.rejected", payload={"application_id": application.id}))
    await db.commit()
    await db.refresh(application)
    return _admin_view(application, applicant)
