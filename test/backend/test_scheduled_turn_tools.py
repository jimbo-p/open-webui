"""Oxy: a scheduled turn is not offered the tools that schedule more turns."""

import asyncio
from types import SimpleNamespace
from unittest.mock import patch

from open_webui.utils.tools import get_builtin_tools


def offered(metadata):
    async def everything_on(*keys):
        return dict.fromkeys(keys, True)

    async def not_set(key, default=None):
        return default

    settings = dict(get_many=everything_on, get=not_set)
    with patch.multiple('open_webui.utils.tools.Config', **settings):
        request = SimpleNamespace(state=SimpleNamespace())
        times = dict.fromkeys(('last_active_at', 'updated_at', 'created_at'), 1)
        user = {'id': 'u1', 'name': 'Ada', 'email': 'ada@example.invalid', 'role': 'admin', **times}
        return set(asyncio.run(get_builtin_tools(request, {'__user__': user, '__metadata__': metadata})))


def test_only_people_schedule_turns():
    scheduling = {'manage_automation', 'list_automations'}
    assert scheduling <= offered({'chat_id': 'c1'})
    scheduled = offered({'chat_id': 'c1', 'automation_id': 'a1'})
    assert scheduled and not scheduled & scheduling
