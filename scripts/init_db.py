from app.db.models import Base
from app.db.session import engine
import asyncio

async def init_db():
    print("Initializing database...")
    async with engine.begin() as conn:
        # In a real project, we use Alembic. For this POC, we'll use Base.metadata.create_all
        # Note: create_all is synchronous in SQLAlchemy usually, but we use a wrapper or run_sync
        await conn.run_sync(Base.metadata.create_all)
    print("Database schema created.")

if __name__ == "__main__":
    asyncio.run(init_db())
