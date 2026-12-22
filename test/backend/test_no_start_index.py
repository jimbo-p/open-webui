"""Fork: chunks are stored without start_index.

Upstream searches the text for every chunk's start (TextSplitter.split_documents). With a token overlap that search is
quadratic: large uploads kept the serving process busy for minutes and failed its health checks (2026-11-20 to 11-24).
Nothing reads the value. Synthetic data only.
"""

from open_webui.retrieval.loaders.base import Document
from open_webui.routers import retrieval

CONFIG = {
    'rag.text_splitter': 'token',
    'rag.tiktoken_encoding_name': 'cl100k_base',
    'rag.chunk_size': 1400,
    'rag.chunk_overlap': 200,
    'rag.chunk_min_size_target': 700,
    'rag.enable_markdown_header_text_splitter': True,
    'rag.embedding_engine': 'openai',
    'rag.embedding_model': 'text-embedding-3-small',
}


def test_token_chunks_carry_no_start_index():
    text = '# Report\n\n' + ''.join(f'seq={index} casing pressure 12.5 psi\n' for index in range(4000))
    docs = [Document(page_content=text, metadata={'name': 'n.txt', 'file_id': 'f'})]
    texts, metadatas = retrieval._chunk_docs(None, docs, 'file-f', CONFIG)
    assert len(texts) > 10
    assert all(metadata['file_id'] == 'f' and 'start_index' not in metadata for metadata in metadatas)
