from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app import crud
from app.core.config import settings
from app.models import User
from app.schemas import UserCreate

engine = create_async_engine(str(settings.DATABASE_URL), pool_pre_ping=True)

SessionLocal = async_sessionmaker(engine, expire_on_commit=False)


async def init_db(session: AsyncSession) -> None:
    # Tables should be created with Alembic migrations
    # But if you don't want to use migrations, create
    # the tables un-commenting the next lines
    # from app.models import Base

    # async with engine.begin() as conn:
    #     await conn.run_sync(Base.metadata.create_all)

    user = await session.scalar(
        select(User).where(User.email == settings.FIRST_SUPERUSER)
    )
    if not user:
        user_in = UserCreate(
            email=settings.FIRST_SUPERUSER,
            password=settings.FIRST_SUPERUSER_PASSWORD,
            is_superuser=True,
        )
        user = await crud.create_user(session=session, user_create=user_in)
