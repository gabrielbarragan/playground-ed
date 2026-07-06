from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.core.auth import get_current_admin, get_admin_course_ids, UserContext
from app.api.admin import process
from app.api.admin.serializer import AdminChangeEmailSerializer, AddChallengeToCourseSerializer
from app.api.courses.serializer import CourseInSerializer

router = APIRouter(prefix="/api/v1/admin", tags=["Admin"])


@router.get("/users")
async def list_users(
    course_id: Optional[str] = Query(default=None),
    include_inactive: bool = Query(default=False),
    ctx: UserContext = Depends(get_current_admin),
):
    """Lista todos los usuarios. Filtrable por curso e incluye inactivos opcionalmente."""
    try:
        return process.list_users(
            course_id=course_id,
            include_inactive=include_inactive,
            admin_course_ids=get_admin_course_ids(ctx),
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.put("/users/{user_id}/activate")
async def activate_user(
    user_id: str,
    _: UserContext = Depends(get_current_admin),
):
    """Activa un usuario desactivado."""
    try:
        return process.set_user_active(user_id, is_active=True)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.put("/users/{user_id}/deactivate")
async def deactivate_user(
    user_id: str,
    _: UserContext = Depends(get_current_admin),
):
    """Desactiva un usuario activo."""
    try:
        return process.set_user_active(user_id, is_active=False)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.get("/courses")
async def list_courses(_: UserContext = Depends(get_current_admin)):
    return process.list_courses()


@router.post("/courses", status_code=status.HTTP_201_CREATED)
async def create_course(
    body: CourseInSerializer,
    _: UserContext = Depends(get_current_admin),
):
    try:
        return process.create_course(name=body.name, code=body.code, description=body.description)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))


@router.patch("/courses/{course_id}/toggle")
async def toggle_course(
    course_id: str,
    _: UserContext = Depends(get_current_admin),
):
    try:
        return process.toggle_course(course_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.get("/courses/{course_id}/detail")
async def course_detail(
    course_id: str,
    _: UserContext = Depends(get_current_admin),
):
    try:
        return process.get_course_detail(course_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.get("/courses/{course_id}/available-challenges")
async def available_challenges_for_course(
    course_id: str,
    _: UserContext = Depends(get_current_admin),
):
    try:
        return process.list_available_challenges_for_course(course_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.post("/courses/{course_id}/challenges")
async def add_challenge_to_course(
    course_id: str,
    body: AddChallengeToCourseSerializer,
    _: UserContext = Depends(get_current_admin),
):
    try:
        return process.add_challenge_to_course(course_id, body.challenge_id)
    except ValueError as e:
        code = status.HTTP_409_CONFLICT if "ya está asignado" in str(e) else status.HTTP_404_NOT_FOUND
        raise HTTPException(status_code=code, detail=str(e))


@router.put("/users/{user_id}/email")
async def change_user_email(
    user_id: str,
    body: AdminChangeEmailSerializer,
    _: UserContext = Depends(get_current_admin),
):
    """Admin cambia el email de un estudiante directamente (sin confirmación)."""
    try:
        return await process.admin_change_email_process(user_id, body.new_email)
    except ValueError as e:
        code = status.HTTP_409_CONFLICT if "uso" in str(e) else status.HTTP_404_NOT_FOUND
        raise HTTPException(status_code=code, detail=str(e))


@router.get("/stats")
async def global_stats(ctx: UserContext = Depends(get_current_admin)):
    """Estadísticas globales: usuarios, ejecuciones y resumen por curso."""
    return process.get_global_stats(admin_course_ids=get_admin_course_ids(ctx))