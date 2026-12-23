"""One worker claims only the timers it can start now; the rest stay due in the database."""

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from open_webui.utils import automations, timers


@pytest.mark.asyncio
async def test_scheduler_claims_only_free_slots_and_keeps_other_schedule_checks_running(monkeypatch):
    finish = asyncio.Event()
    claims, dispatched = [], []

    async def claim(now, limit):
        claims.append(limit)
        return [(f'timer-{len(dispatched) + n}', 'claim') for n in range(limit)]

    async def dispatch(app, timer_id, claim_id):
        dispatched.append(timer_id)
        await finish.wait()

    async def short_sleep(seconds):
        await asyncio.sleep(0.001)

    config = AsyncMock(return_value=False)
    monkeypatch.setattr(
        automations,
        'asyncio',
        SimpleNamespace(create_task=asyncio.create_task, sleep=short_sleep, Task=asyncio.Task),
    )
    monkeypatch.setattr(automations, 'TIMER_MAX_CONCURRENT', 2)
    monkeypatch.setattr(automations.Config, 'get', config)
    monkeypatch.setattr(timers, 'claim_due_timers', claim)
    monkeypatch.setattr(timers, 'execute_due_timer', dispatch)
    scheduler = asyncio.create_task(automations.scheduler_worker_loop(SimpleNamespace()))
    try:
        for _ in range(30):
            await asyncio.sleep(0.001)
        assert claims == [2]
        assert len(dispatched) == 2
        assert {call.args[0] for call in config.await_args_list} >= {'automations.enable', 'calendar.enable'}
        finish.set()
        for _ in range(30):
            await asyncio.sleep(0.001)
        assert len(dispatched) > 2 and set(claims) == {2}
    finally:
        finish.set()
        scheduler.cancel()
        with pytest.raises(asyncio.CancelledError):
            await scheduler
