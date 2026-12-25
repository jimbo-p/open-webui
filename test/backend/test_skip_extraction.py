import zipfile

import pytest
from open_webui.retrieval.skip_extraction import skip_archive_reason, skip_extraction_reason, skip_extraction_stub


@pytest.mark.parametrize(
    'extension',
    [
        'csv',
        'tsv',
        'tab',
        'xls',
        'xlsx',
        'xlsm',
        'xlsb',
        'xlt',
        'xltx',
        'xltm',
        'xla',
        'xlam',
        'ods',
        'ots',
        'fods',
        'numbers',
    ],
)
def test_spreadsheet_extensions_skip_extraction(extension):
    assert skip_extraction_reason(f'report.{extension.upper()}') == extension


@pytest.mark.parametrize(
    'content_type',
    [
        'text/csv',
        'text/tab-separated-values',
        'application/vnd.ms-excel',
        'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        'application/vnd.ms-excel.sheet.macroEnabled.12',
        'application/vnd.ms-excel.sheet.binary.macroEnabled.12',
        'application/vnd.oasis.opendocument.spreadsheet',
        'application/vnd.apple.numbers',
    ],
)
def test_spreadsheet_mime_types_skip_extraction(content_type):
    assert skip_extraction_reason('report', f'{content_type}; charset=utf-8') == content_type.lower()


def test_searchable_document_formats_are_not_skipped():
    assert skip_extraction_reason('report.pdf', 'application/pdf') is None
    assert (
        skip_extraction_reason(
            'report.docx',
            'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        )
        is None
    )


def test_skip_stub_describes_structured_data_and_original_blob():
    stub = skip_extraction_stub('report.csv', 'file-id', 'csv')

    assert 'stored as the original blob (id file-id)' in stub
    assert 'structured/tabular data' in stub
    assert 'Use python against the original file.' in stub


def archive(folder, **sizes):
    path = folder / 'upload.zip'
    with zipfile.ZipFile(path, 'w') as target:
        for name, size in sizes.items():
            target.writestr(name, b'x' * size)
    return str(path)


@pytest.mark.parametrize(
    'sizes',
    [
        {'pack/': 0, 'pack/daily.csv': 90_000, 'pack/READ ME.txt': 80},
        {'wells.shp': 5000, 'wells.shx': 500, 'wells.dbf': 9000, 'wells.prj': 400, 'wells.shp.xml': 700},
    ],
)
def test_zip_of_data_files_skips_extraction(tmp_path, sizes):
    path = archive(tmp_path, **sizes)
    assert skip_archive_reason('Upload.ZIP', path) == 'zip of data files'
    assert skip_archive_reason('deck.pptx', path) is None


@pytest.mark.parametrize(
    'sizes',
    [
        {'daily.csv': 900_000, 'report.pdf': 1000},
        {'letter.docx': 9000, 'memo.docx': 9000},
        {'index.html': 900, 'data.csv': 50_000},
        {'notes.txt': 50_000, 'wells.csv': 1000},
        {'photo.png': 50_000},
        {},
    ],
)
def test_other_zips_are_still_extracted(tmp_path, sizes):
    assert skip_archive_reason('upload.zip', archive(tmp_path, **sizes)) is None


def test_broken_zip_is_left_to_the_loader(tmp_path):
    path = tmp_path / 'upload.zip'
    path.write_bytes(b'not a zip')
    assert skip_archive_reason('upload.zip', str(path)) is None
