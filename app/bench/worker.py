"""Run a standalone queue consumer for deployments with a separate API."""

import asyncio

from app.bench.store import initialize, worker
from app.db.session import engine


async def main():
    try:
        await initialize()
        await worker()
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
