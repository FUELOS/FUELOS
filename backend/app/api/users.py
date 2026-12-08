"""
FuelOS — User API Router.
Kullanıcı CRUD işlemleri.
- SuperAdmin: Şirketteki tüm kullanıcıları yönetir.
- StationManager: Kendi istasyonundaki kasiyerleri yönetir.
"""

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.user import NORMALIZED_EMAIL_INDEX, User, normalized_email_expression
from app.models.station import Station
from app.models.base import UserRole
from app.auth.dependencies import get_current_user, require_role
from app.auth.security import hash_password
from app.schemas.user import UserCreate, UserUpdate, UserResponse

router = APIRouter(prefix="/api/users", tags=["Users"])


def _email_conflict() -> HTTPException:
    return HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Bu e-posta zaten kayıtlı")


async def _flush_user(db: AsyncSession):
    try:
        await db.flush()
    except IntegrityError as exc:
        original = exc.orig
        constraint = getattr(original, "constraint_name", None)
        sqlstate = getattr(original, "sqlstate", None)
        if sqlstate == "23505" and constraint in {
            NORMALIZED_EMAIL_INDEX,
            "users_email_key",
            "ix_users_email",
        }:
            raise _email_conflict() from None
        raise


@router.get("", response_model=list[UserResponse])
async def list_users(
    current_user: User = Depends(
        require_role(UserRole.SUPER_ADMIN, UserRole.STATION_MANAGER)
    ),
    db: AsyncSession = Depends(get_db),
):
    """
    Kullanıcıları listeler.
    - SuperAdmin: Şirketteki tüm kullanıcılar.
    - StationManager: Kendi istasyonundaki kullanıcılar.
    """
    query = select(User).where(User.company_id == current_user.company_id)

    if current_user.role == UserRole.STATION_MANAGER:
        query = query.where(User.station_id == current_user.station_id)

    query = query.order_by(User.full_name)
    result = await db.execute(query)
    return result.scalars().all()


@router.get("/{user_id}", response_model=UserResponse)
async def get_user(
    user_id: uuid.UUID,
    current_user: User = Depends(
        require_role(UserRole.SUPER_ADMIN, UserRole.STATION_MANAGER)
    ),
    db: AsyncSession = Depends(get_db),
):
    """Tek kullanıcı detayı."""
    query = select(User).where(
        User.id == user_id,
        User.company_id == current_user.company_id,
    )

    if current_user.role == UserRole.STATION_MANAGER:
        query = query.where(User.station_id == current_user.station_id)

    result = await db.execute(query)
    user = result.scalar_one_or_none()

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Kullanıcı bulunamadı veya erişim yetkiniz yok",
        )
    return user


@router.post("", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(
    data: UserCreate,
    current_user: User = Depends(
        require_role(UserRole.SUPER_ADMIN, UserRole.STATION_MANAGER)
    ),
    db: AsyncSession = Depends(get_db),
):
    """
    Yeni kullanıcı oluşturur.
    - SuperAdmin: Her rolde kullanıcı oluşturabilir.
    - StationManager: Sadece Cashier oluşturabilir (kendi istasyonunda).
    """
    # ── Yetki kontrolleri ──

    # StationManager sadece Cashier oluşturabilir
    if current_user.role == UserRole.STATION_MANAGER:
        if data.role != UserRole.CASHIER:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="İstasyon yöneticisi sadece kasiyer oluşturabilir",
            )
        # StationManager kendi istasyonuna atayabilir
        data.station_id = current_user.station_id

    # SuperAdmin dışında station_id zorunlu (StationManager, Cashier)
    if data.role in (UserRole.STATION_MANAGER, UserRole.CASHIER) and data.station_id is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="StationManager ve Cashier için istasyon seçimi zorunludur",
        )

    # SuperAdmin'in station_id'si null olmalı
    if data.role == UserRole.SUPER_ADMIN:
        data.station_id = None

    # station_id geçerliliği — aynı şirkete ait mi?
    if data.station_id is not None:
        station_result = await db.execute(
            select(Station).where(
                Station.id == data.station_id,
                Station.company_id == current_user.company_id,
            )
        )
        if station_result.scalar_one_or_none() is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Belirtilen istasyon bulunamadı veya şirketinize ait değil",
            )

    # E-posta benzersizlik kontrolü
    existing = await db.scalar(
        select(User.id).where(normalized_email_expression(User.email) == data.email).limit(1)
    )
    if existing is not None:
        raise _email_conflict()

    user = User(
        company_id=current_user.company_id,
        station_id=data.station_id,
        email=data.email,
        hashed_password=hash_password(data.password),
        full_name=data.full_name,
        role=data.role,
    )
    db.add(user)
    await _flush_user(db)
    await db.refresh(user)
    return user


@router.patch("/{user_id}", response_model=UserResponse)
async def update_user(
    user_id: uuid.UUID,
    data: UserUpdate,
    current_user: User = Depends(
        require_role(UserRole.SUPER_ADMIN, UserRole.STATION_MANAGER)
    ),
    db: AsyncSession = Depends(get_db),
):
    """
    Kullanıcı bilgilerini günceller.
    - SuperAdmin: Şirketindeki herkesi güncelleyebilir.
    - StationManager: Sadece kendi istasyonundaki kasiyerleri güncelleyebilir.
    """
    query = select(User).where(
        User.id == user_id,
        User.company_id == current_user.company_id,
    )

    if current_user.role == UserRole.STATION_MANAGER:
        query = query.where(
            User.station_id == current_user.station_id,
            User.role == UserRole.CASHIER,
        )

    result = await db.execute(query)
    user = result.scalar_one_or_none()

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Kullanıcı bulunamadı veya düzenleme yetkiniz yok",
        )

    # Kendini deaktif edemez
    update_data = data.model_dump(exclude_unset=True)
    if current_user.role == UserRole.STATION_MANAGER:
        if ('role' in update_data and update_data['role'] != UserRole.CASHIER) or (
            'station_id' in update_data and update_data['station_id'] != current_user.station_id
        ):
            raise HTTPException(status_code=403, detail="Yalnızca kendi istasyonunuzdaki kasiyerleri yönetebilirsiniz")
    role = update_data.get('role', user.role)
    station_id = update_data.get('station_id', user.station_id)
    if role is None:
        raise HTTPException(status_code=422, detail="Kullanıcı rolü boş olamaz")
    if role == UserRole.SUPER_ADMIN:
        update_data['station_id'] = None
    else:
        if station_id is None:
            raise HTTPException(status_code=422, detail="Bu rol için istasyon zorunludur")
        station = await db.scalar(select(Station).where(
            Station.id == station_id, Station.company_id == current_user.company_id,
        ))
        if station is None:
            raise HTTPException(status_code=404, detail="İstasyon bulunamadı")
    if update_data.get("is_active") is False and user.id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Kendi hesabınızı deaktif edemezsiniz",
        )

    # E-posta değişiyorsa benzersizlik kontrolü
    if "email" in update_data and update_data["email"] != user.email:
        existing = await db.scalar(
            select(User.id).where(
                normalized_email_expression(User.email) == update_data["email"], User.id != user.id,
            ).limit(1)
        )
        if existing is not None:
            raise _email_conflict()

    # Şifre değişiyorsa hashle
    if "password" in update_data:
        password = update_data.pop("password")
        if password:
            update_data["hashed_password"] = hash_password(password)

    for field, value in update_data.items():
        setattr(user, field, value)

    await _flush_user(db)
    await db.refresh(user)
    return user
