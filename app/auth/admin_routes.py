
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.database import SessionLocal
from app.models.user import User
from app.auth.dependencies import require_admin
from app.auth.security import hash_password

router = APIRouter(
    prefix="/admin/users",
    tags=["User Management"]
)

VALID_ROLES = {"student", "faculty", "hod", "parent", "admin"}


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def user_response(user):
    return {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "role": user.role,
        "is_active": user.is_active
    }


def ensure_another_admin_exists(db, user):
    if user.role.lower() == "admin" and user.is_active:
        count = db.query(User).filter(
            User.role == "admin",
            User.is_active == True,
            User.id != user.id
        ).count()

        if count == 0:
            raise HTTPException(
                status_code=400,
                detail="Cannot deactivate or remove the last active administrator"
            )


class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=100)
    email: str = Field(min_length=5, max_length=150)
    password: str = Field(min_length=8)
    role: str


class UserUpdate(BaseModel):
    username: str | None = Field(default=None, min_length=3, max_length=100)
    email: str | None = Field(default=None, min_length=5, max_length=150)
    password: str | None = Field(default=None, min_length=8)
    role: str | None = None


class UserStatus(BaseModel):
    is_active: bool


@router.get("")
def list_users(
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    users = db.query(User).order_by(User.id).all()
    return [user_response(user) for user in users]


@router.post("", status_code=201)
def create_user(
    request: UserCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    role = request.role.strip().lower()

    if role not in VALID_ROLES:
        raise HTTPException(400, "Invalid user role")

    email = request.email.strip().lower()
    username = request.username.strip()

    if "@" not in email:
        raise HTTPException(400, "Enter a valid email address")

    existing = db.query(User).filter(
        (User.username == username) | (User.email == email)
    ).first()

    if existing:
        raise HTTPException(
            409,
            "Username or email already exists"
        )

    user = User(
        username=username,
        email=email,
        hashed_password=hash_password(request.password),
        role=role,
        is_active=True
    )

    try:
        db.add(user)
        db.commit()
        db.refresh(user)
        return user_response(user)

    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Username or email already exists")


@router.put("/{user_id}")
def update_user(
    user_id: int,
    request: UserUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    user = db.query(User).filter(User.id == user_id).first()

    if not user:
        raise HTTPException(404, "User not found")

    changes = request.model_dump(exclude_unset=True)

    if "role" in changes:
        role = changes["role"]

        if not role or role.strip().lower() not in VALID_ROLES:
            raise HTTPException(400, "Invalid user role")

        changes["role"] = role.strip().lower()

    if "username" in changes:
        if not changes["username"]:
            raise HTTPException(400, "Username cannot be empty")
        changes["username"] = changes["username"].strip()

    if "email" in changes:
        if not changes["email"] or "@" not in changes["email"]:
            raise HTTPException(400, "Enter a valid email address")
        changes["email"] = changes["email"].strip().lower()

    if "password" in changes:
        if not changes["password"]:
            raise HTTPException(400, "Password cannot be empty")
        changes["hashed_password"] = hash_password(
            changes.pop("password")
        )

    for field in ("username", "email"):
        if field in changes:
            duplicate = db.query(User).filter(
                getattr(User, field) == changes[field],
                User.id != user_id
            ).first()

            if duplicate:
                raise HTTPException(
                    409,
                    f"{field.capitalize()} already exists"
                )

    if (
        changes.get("role") == "admin"
        and not user.is_active
    ):
        pass

    if changes.get("role") != "admin" and user.role.lower() == "admin":
        ensure_another_admin_exists(db, user)

    for field, value in changes.items():
        setattr(user, field, value)

    try:
        db.commit()
        db.refresh(user)
        return user_response(user)
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Username or email already exists")


@router.patch("/{user_id}/status")
def change_user_status(
    user_id: int,
    request: UserStatus,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    user = db.query(User).filter(User.id == user_id).first()

    if not user:
        raise HTTPException(404, "User not found")

    if user.id == admin.id and not request.is_active:
        raise HTTPException(
            400,
            "You cannot deactivate your own account"
        )

    if user.is_active and not request.is_active:
        ensure_another_admin_exists(db, user)

    user.is_active = request.is_active
    db.commit()
    db.refresh(user)

    return user_response(user)


@router.delete("/{user_id}")
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    user = db.query(User).filter(User.id == user_id).first()

    if not user:
        raise HTTPException(404, "User not found")

    if user.id == admin.id:
        raise HTTPException(
            400,
            "You cannot delete your own account"
        )

    ensure_another_admin_exists(db, user)

    # Soft delete preserves audit history and database relationships.
    user.is_active = False
    db.commit()

    return {
        "message": "User deactivated successfully",
        "user_id": user_id
    }
