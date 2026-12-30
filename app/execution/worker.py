import asyncio
import uuid
import os
from datetime import datetime, timedelta
from sqlalchemy import text
from app.db.session import async_session
from app.execution.loop import run_agent_loop
from app.tools.gateway import ToolGateway
from app.providers.mock import MockModelProvider
from app.execution.recorder import TraceRecorder

class EvaluationWorker:
    def __init__(self, worker_id: str = None):
        self.worker_id = worker_id or f"worker_{uuid.uuid4().hex[:6]}"
        self.is_running = True

    async def claim_job(self, session):
        """
        Implements the 'SKIP LOCKED' pattern from Section 17.
        """
        # We simulate the Job table logic using the 'attempts' table for this POC
        # A real system would have a dedicated 'jobs' table.
        query = text("""
            UPDATE attempts
            SET status = 'running',
                worker_id = :worker_id,
                lease_expires_at = now() + interval '60 seconds'
            WHERE id = (
                SELECT id FROM attempts
                WHERE status = 'queued'
                ORDER BY created_at
                FOR UPDATE SKIP LOCKED
                LIMIT 1
            )
            RETURNING id, run_id;
        """)
        result = await session.execute(query, {"worker_id": self.worker_id})
        return result.fetchone()

    async def process_attempt(self, attempt_id: str, run_id: str, session):
        print(f"[{self.worker_id}] Processing attempt {attempt_id} for run {run_id}")

        # 1. Setup Context (In real system: fetch Run and Task from DB)
        recorder = TraceRecorder(attempt_id=attempt_id)
        gateway = ToolGateway(environment_id="env_1", customer_id="cust_12")
        model = MockModelProvider()

        # 2. Execute Loop
        await run_agent_loop(
            messages=[{"role": "user", "content": "Refund my order"}],
            model=model,
            gateway=gateway,
            recorder=recorder,
            tools_schemas=[]
        )

        # 3. Mark as completed
        await session.execute(
            text("UPDATE attempts SET status = 'completed', finished_at = :now WHERE id = :id"),
            {"now": datetime.utcnow(), "id": attempt_id}
        )
        await session.commit()

    async def run(self):
        print(f"Worker {self.worker_id} started. Polling for jobs...")
        while self.is_running:
            try:
                async with async_session() as session:
                    # 1. Try to recover any expired leases before claiming new work
                    await self.recover_expired_leases(session)

                    # 2. Claim new work
                    job = await self.claim_job(session)
                    if job:
                        await self.process_attempt(job.id, job.run_id, session)
                    else:
                        await asyncio.sleep(5)
            except Exception as e:
                print(f"Worker error: {e}")
                await asyncio.sleep(1)

    async def recover_expired_leases(self, session):
        """
        Identifies attempts that have timed out and resets them to 'queued'.
        This ensures that crashed workers don't leave jobs in 'running' state forever.
        """
        query = text("""
            UPDATE attempts
            SET status = 'queued',
                worker_id = NULL,
                lease_expires_at = NULL
            WHERE status = 'running'
              AND lease_expires_at < now();
        """)
        result = await session.execute(query)
        if result.rowcount > 0:
            print(f"[{self.worker_id}] Recovered {result.rowcount} expired jobs.")
        await session.commit()


if __name__ == "__main__":
    worker = EvaluationWorker()
    asyncio.run(worker.run())
