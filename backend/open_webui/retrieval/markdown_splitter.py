"""Bound long-line filtering while preserving upstream paragraph boundaries."""

from collections.abc import Iterator

from langchain_core.documents import Document
from langchain_text_splitters import MarkdownHeaderTextSplitter

# Most characters one C-level string call handles here, so the GIL is released
# between steps (about 1-40 ms each).
STEP_CHARS = 1 << 20


def iter_lines(text: str) -> Iterator[str]:
    """Yield the items of ``text.split('\\n')``, about STEP_CHARS characters at a time."""
    start, end = 0, len(text)
    while start + STEP_CHARS < end:
        cut = text.find('\n', start + STEP_CHARS)
        if cut < 0:
            break
        yield from text[start:cut].split('\n')
        start = cut + 1
    yield from text[start:].split('\n')


def keep_printable(text: str) -> str:
    """Return ``''.join(filter(str.isprintable, text))``, in steps of STEP_CHARS."""
    if len(text) <= STEP_CHARS:
        return ''.join(filter(str.isprintable, text))
    parts = []
    for start in range(0, len(text), STEP_CHARS):
        part = text[start : start + STEP_CHARS]
        parts.append(part if part.isprintable() else ''.join(filter(str.isprintable, part)))
    return ''.join(parts)


class LinearMarkdownHeaderTextSplitter(MarkdownHeaderTextSplitter):
    # langchain grows chunks with string +=, quadratic on large documents.
    def aggregate_lines_to_chunks(self, lines: list[dict]) -> list[Document]:
        chunks = []
        for line in lines:
            if chunks and chunks[-1]['metadata'] == line['metadata']:
                chunks[-1]['contents'].append(line['content'])
            elif (
                chunks
                and len(chunks[-1]['metadata']) < len(line['metadata'])
                and chunks[-1]['contents'][-1].split('\n')[-1][0] == '#'
                and not self.strip_headers
            ):
                chunks[-1]['contents'].append(line['content'])
                chunks[-1]['metadata'] = line['metadata']
            else:
                chunks.append({'contents': [line['content']], 'metadata': line['metadata']})

        return [Document(page_content='\n\n'.join(chunk['contents']), metadata=chunk['metadata']) for chunk in chunks]

    def split_text(self, text: str) -> list[Document]:
        # Copy of langchain-text-splitters 1.1.2 MarkdownHeaderTextSplitter.split_text.
        # Only iter_lines() (was text.split('\n')) and keep_printable() (was
        # ''.join(filter(str.isprintable, ...))) differ; both give identical results.
        lines_with_metadata: list[dict] = []
        current_content: list[str] = []
        current_metadata: dict[str, str] = {}
        header_stack: list[dict] = []
        initial_metadata: dict[str, str] = {}
        in_code_block = False
        opening_fence = ''

        for line in iter_lines(text):
            stripped_line = keep_printable(line.strip())
            if not in_code_block:
                # Exclude inline code spans
                if stripped_line.startswith('```') and stripped_line.count('```') == 1:
                    in_code_block = True
                    opening_fence = '```'
                elif stripped_line.startswith('~~~'):
                    in_code_block = True
                    opening_fence = '~~~'
            elif stripped_line.startswith(opening_fence):
                in_code_block = False
                opening_fence = ''

            if in_code_block:
                current_content.append(stripped_line)
                continue

            for sep, name in self.headers_to_split_on:
                is_standard_header = stripped_line.startswith(sep) and (
                    len(stripped_line) == len(sep) or stripped_line[len(sep)] == ' '
                )
                is_custom_header = self._is_custom_header(stripped_line, sep)

                if is_standard_header or is_custom_header:
                    if name is not None:
                        if sep in self.custom_header_patterns:
                            current_header_level = self.custom_header_patterns[sep]
                        else:
                            current_header_level = sep.count('#')

                        while header_stack and header_stack[-1]['level'] >= current_header_level:
                            popped_header = header_stack.pop()
                            if popped_header['name'] in initial_metadata:
                                initial_metadata.pop(popped_header['name'])

                        if is_custom_header:
                            header_text = stripped_line[len(sep) : -len(sep)].strip()
                        else:
                            header_text = stripped_line[len(sep) :].strip()

                        header_stack.append({'level': current_header_level, 'name': name, 'data': header_text})
                        initial_metadata[name] = header_text

                    if current_content:
                        lines_with_metadata.append(
                            {'content': '\n'.join(current_content), 'metadata': current_metadata.copy()}
                        )
                        current_content.clear()

                    if not self.strip_headers:
                        current_content.append(stripped_line)

                    break
            else:
                if stripped_line:
                    current_content.append(stripped_line)
                elif current_content:
                    lines_with_metadata.append(
                        {'content': '\n'.join(current_content), 'metadata': current_metadata.copy()}
                    )
                    current_content.clear()

            current_metadata = initial_metadata.copy()

        if current_content:
            lines_with_metadata.append({'content': '\n'.join(current_content), 'metadata': current_metadata})

        if not self.return_each_line:
            return self.aggregate_lines_to_chunks(lines_with_metadata)
        return [Document(page_content=chunk['content'], metadata=chunk['metadata']) for chunk in lines_with_metadata]
