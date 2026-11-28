"""Oversized tool results are cut to what a model can read instead of failing the turn."""

import json
from unittest.mock import AsyncMock

import pytest
from open_webui.utils import middleware


@pytest.mark.asyncio
async def test_results_within_the_limit_are_unchanged(monkeypatch):
    monkeypatch.setattr(middleware.Config, 'get', AsyncMock(return_value=4_000_000))
    result = 'x' * 1000
    processed, files, embeds = await middleware.process_tool_result(None, 'search_web', result, 'builtin')
    assert processed == result and files == [] and embeds == []


@pytest.mark.asyncio
async def test_an_oversized_result_keeps_its_start_and_says_how_much_was_cut(monkeypatch):
    monkeypatch.setattr(middleware.Config, 'get', AsyncMock(return_value=1000))
    result = {'rows': [f'row {index}' for index in range(5000)]}
    processed, _, _ = await middleware.process_tool_result(None, 'tool_search_microapp_post', result, 'external')
    serialized = json.dumps(result, separators=(',', ':'), ensure_ascii=False)
    assert processed == f'{serialized[:1000]}\n\n[Truncated: {len(serialized)} characters, limit 1000]'


@pytest.mark.asyncio
async def test_a_truncated_file_read_adds_no_citation_copy(monkeypatch):
    monkeypatch.setattr(middleware.Config, 'get', AsyncMock(return_value=1000))
    result = json.dumps({'id': 'f1', 'filename': 'big.csv', 'content': 'a,b\n' * 10_000})
    processed, _, _ = await middleware.process_tool_result(None, 'view_file', result, 'builtin')
    assert len(processed) < 1200
    # The full file text is no longer duplicated into the message's sources.
    assert middleware.get_citation_source_from_tool_result('view_file', {}, processed) == []
    assert middleware.get_citation_source_from_tool_result('view_file', {}, result)[0]['document'] == ['a,b\n' * 10_000]
