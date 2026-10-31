"""
Local dev runner - creates SQLite DB tables then starts the FastAPI server.
Usage: python run_local.py
"""
import asyncio
import uvicorn
from app.db.session import engine
from app.db.models import Base

async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("Database tables created (SQLite: agent_eval.db)")

if __name__ == "__main__":
    asyncio.run(init_db())
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
