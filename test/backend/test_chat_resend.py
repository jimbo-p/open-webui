"""Oxy: a model call that got no response at all is sent once more."""

import asyncio
import socket
import struct

import aiohttp
import pytest
from aiohttp import web
from open_webui.routers.openai import _request_chat


async def ask(silent_calls, stream=True, drop=False, reset=False):
    """Ask a provider that ignores the first calls. Returns its answer and how often it was called."""
    calls = 0

    async def provider(request):
        nonlocal calls
        calls += 1
        assert await request.json() == {'q': 1}
        if calls <= silent_calls:
            if reset:
                request.transport.get_extra_info('socket').setsockopt(
                    socket.SOL_SOCKET, socket.SO_LINGER, struct.pack('ii', 1, 0)
                )
            if drop or reset:
                request.transport.close()
            await asyncio.sleep(0 if drop or reset else 0.5)
        return web.Response(text='answer')

    app = web.Application()
    app.router.add_post('/', provider)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, '127.0.0.1', 0)
    await site.start()
    port = site._server.sockets[0].getsockname()[1]
    try:
        async with aiohttp.ClientSession() as session:
            try:
                response = await _request_chat(
                    session,
                    method='POST',
                    url=f'http://127.0.0.1:{port}/',
                    data='{"q": 1}',
                    headers={'Content-Type': 'application/json'},
                    # As get_client_timeout sets them: only a stream has a limit for silence.
                    timeout=aiohttp.ClientTimeout(total=5 if stream else 0.1, sock_read=0.1 if stream else None),
                )
                return await response.text(), calls
            except (aiohttp.ClientError, TimeoutError) as error:
                return type(error).__name__, calls
    finally:
        await runner.cleanup()


@pytest.mark.parametrize(
    ('case', 'expected'),
    [
        (dict(silent_calls=0), ('answer', 1)),
        (dict(silent_calls=1), ('answer', 2)),
        (dict(silent_calls=1, drop=True), ('answer', 2)),
        (dict(silent_calls=1, reset=True), ('answer', 2)),
        (dict(silent_calls=9), ('SocketTimeoutError', 2)),
        (dict(silent_calls=1, stream=False), ('TimeoutError', 1)),
        (dict(silent_calls=1, stream=False, drop=True), ('answer', 2)),
        (dict(silent_calls=9, stream=False, drop=True), ('ServerDisconnectedError', 2)),
    ],
)
def test_one_more_try(case, expected):
    assert asyncio.run(ask(**case)) == expected
