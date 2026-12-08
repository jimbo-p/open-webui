"""Schema verification on a pgvector runtime login must only read catalog metadata."""

from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from sqlalchemy.exc import NoSuchTableError

from open_webui.retrieval.vector.dbs import pgvector as pg


@pytest.fixture
def schema(monkeypatch):
    vector = pg.Vector(dim=512)
    table = SimpleNamespace(columns={'vector': SimpleNamespace(type=vector)})
    monkeypatch.setattr(pg, 'Table', Mock(return_value=table))
    monkeypatch.setattr(pg, 'VECTOR_LENGTH', 512)
    monkeypatch.setattr(pg, 'USE_HALFVEC', False)
    monkeypatch.setattr(pg, 'VECTOR_OPCLASS', 'vector_cosine_ops')
    monkeypatch.setattr(pg, 'PGVECTOR_INDEX_METHOD', 'hnsw')
    monkeypatch.setattr(pg, 'PGVECTOR_DB_URL', '')
    monkeypatch.setattr(pg, 'PGVECTOR_PGCRYPTO', False)
    monkeypatch.setattr(pg, 'PGVECTOR_MANAGE_SCHEMA', False)
    session = Mock()
    monkeypatch.setattr(pg, 'ScopedSession', session)
    create_all = Mock()
    monkeypatch.setattr(pg.Base.metadata, 'create_all', create_all)
    indexes = {
        'idx_document_chunk_vector': ('hnsw', 'vector', 'vector_cosine_ops', None),
        'idx_document_chunk_collection_name': ('btree', 'collection_name', 'text_ops', None),
        'idx_document_chunk_text_search': ('gin', None, 'tsvector_ops', "to_tsvector('simple'::regconfig, COALESCE(text, ''::text))"),
    }
    metadata_indexes = [
        ('existing_' + key, 'btree', 'collection_name', 'text_ops', f"(vmetadata ->> '{key}'::text)", 2)
        for key in ('file_id', 'hash')
    ]
    statements = []
    session.scalars.return_value = ['vector']

    def execute(stmt, *args):
        query = str(stmt).strip()
        statements.append(query)
        if 'FROM pg_catalog.pg_index' in query:
            return [(name, *values, 1) for name, values in indexes.items()] + metadata_indexes
        if 'SELECT extversion' in query:
            return Mock(scalar=lambda: '0.8.3')
        return Mock(scalar=lambda: None)

    session.execute.side_effect = execute
    return SimpleNamespace(metadata_indexes=metadata_indexes, table=table, indexes=indexes, session=session, create_all=create_all, statements=statements)


@pytest.mark.parametrize('language', ['simple', 'english'])
def test_provisioned_schema_is_read_only(schema, monkeypatch, language):
    monkeypatch.setattr(pg, 'PGVECTOR_ITERATIVE_SCAN', 'strict_order')
    schema.indexes['idx_document_chunk_text_search'] = (
        'gin', None, 'tsvector_ops', f"to_tsvector('{language}'::regconfig, COALESCE(text, ''::text))",
    )
    client = pg.PgvectorClient()
    assert client.iterative_scan_sql == 'SET LOCAL hnsw.iterative_scan = strict_order'
    assert all(sql.startswith('SELECT') for sql in schema.statements)
    assert all(str(call.args[0]).strip().startswith('SELECT') for call in schema.session.scalars.call_args_list)
    schema.create_all.assert_not_called()
    schema.session.commit.assert_called_once()


@pytest.mark.parametrize(
    ('missing', 'message'), [('extension', 'extension'), ('table', 'document_chunk'), ('dimension', 'dimension'),
                             ('type', 'column type'), ('vector_index', 'idx_document_chunk_vector'),
                             ('collection_index', 'idx_document_chunk_collection_name'),
                             ('text_index', 'idx_document_chunk_text_search')],
)
def test_provisioned_schema_fails_on_incomplete_objects(schema, monkeypatch, missing, message):
    if missing == 'extension':
        schema.session.scalars.return_value = []
    elif missing == 'table':
        pg.Table.side_effect = NoSuchTableError('document_chunk')
    elif missing == 'dimension':
        schema.table.columns['vector'].type = pg.Vector()
    elif missing == 'type':
        schema.table.columns['vector'].type = pg.HALFVEC(dim=512)
    elif missing == 'vector_index':
        schema.indexes['idx_document_chunk_vector'] = ('hnsw', 'vector', 'vector_l2_ops', None)
    elif missing == 'collection_index':
        del schema.indexes['idx_document_chunk_collection_name']
    else:
        schema.indexes['idx_document_chunk_text_search'] = ('gin', None, 'tsvector_ops', "to_tsvector('simple', id)")
    with pytest.raises(Exception, match=message):
        pg.PgvectorClient()
    schema.session.rollback.assert_called_once()
    schema.create_all.assert_not_called()


def test_managed_schema_still_initializes(schema, monkeypatch):
    monkeypatch.setattr(pg, 'PGVECTOR_MANAGE_SCHEMA', True)
    monkeypatch.setattr(pg, 'PGVECTOR_CREATE_EXTENSION', True)
    pg.PgvectorClient()
    schema.create_all.assert_called_once()
    assert any('CREATE EXTENSION IF NOT EXISTS vector' in sql for sql in schema.statements)
    for name in schema.indexes:
        assert any(f'CREATE INDEX IF NOT EXISTS {name}' in sql for sql in schema.statements)
    schema.session.commit.assert_called_once()

def test_missing_metadata_index_requires_operator(schema):
    schema.metadata_indexes.pop()
    with pytest.raises(RuntimeError, match='hash metadata index'):
        pg.PgvectorClient()
    schema.create_all.assert_not_called()
