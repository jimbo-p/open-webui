"""Large uploads must not turn every token into a Python object."""

import random

import pytest
import tiktoken

from open_webui.retrieval.splitters import TokenTextSplitter
from open_webui.routers.retrieval import get_splitter_length_function

SPECIAL = '<|endoftext|>'
ENCODING = tiktoken.Encoding(
    'bytes-and-pairs',
    pat_str=r'[^\s]+|\s+',
    mergeable_ranks={bytes([i]): i for i in range(256)} | {b'th': 256, b'the': 257, b'an': 258},
    special_tokens={SPECIAL: 300},
)


@pytest.fixture(autouse=True)
def encoding(monkeypatch):
    monkeypatch.setattr(tiktoken, 'get_encoding', lambda name: ENCODING)


def chunks_from_a_list(text, size, overlap):
    ids = ENCODING.encode(text, disallowed_special=())
    if not ids:
        return []
    starts = range(0, max(len(ids) - overlap, 1), size - overlap)
    return [chunk for chunk in (ENCODING.decode(ids[start : start + size]) for start in starts) if chunk]


@pytest.mark.parametrize('size,overlap', [(7, 2), (10, 0), (1, 0), (500, 499)])
def test_chunks_are_the_same_as_from_a_list(size, overlap):
    source = random.Random(size)
    words = ['the', 'than', 'ähnlich', '數據', '🙂', SPECIAL, 'a', '\n']
    for length in (0, 1, 2, 9, 400):
        text = ' '.join(source.choices(words, k=length))
        splitter = TokenTextSplitter(encoding_name='any', disallowed_special=(), chunk_size=size, chunk_overlap=overlap)
        assert splitter.split_text(text) == chunks_from_a_list(text, size, overlap)


def test_special_tokens_are_still_refused():
    splitter = TokenTextSplitter(encoding_name='any', chunk_size=5, chunk_overlap=1)
    with pytest.raises(ValueError):
        splitter.split_text(f'before {SPECIAL} after')


def test_neither_splitting_nor_counting_builds_a_list(monkeypatch):
    text = 'the thing and another thing ' * 40
    expected = len(ENCODING.encode(text))
    monkeypatch.setattr(tiktoken.Encoding, 'encode', lambda *a, **k: pytest.fail('built a list of every token'))
    assert TokenTextSplitter(encoding_name='any', chunk_size=50, chunk_overlap=5).split_text(text)
    count = get_splitter_length_function(None, {'rag.text_splitter': 'token', 'rag.tiktoken_encoding_name': 'any'})
    assert count(text) == expected
