"""Create the application tables and seed a fresh workspace once."""

import asyncio

from app.bench.store import initialize
from app.db.session import engine


async def init_db():
    try:
        await initialize()
        print("Workspace ready.")
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(init_db())
