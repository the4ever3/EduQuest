def _escape_text(value: str) -> str:
    return (
        value.replace('\\', '\\\\')
        .replace('(', '\\(')
        .replace(')', '\\)')
        .replace('\r', ' ')
        .replace('\n', ' ')
    )


def build_simple_pdf(title: str, lines: list[str]) -> bytes:
    all_lines = [title, ''] + lines
    lines_per_page = 44
    chunks = [all_lines[i:i + lines_per_page] for i in range(0, len(all_lines), lines_per_page)] or [[]]

    objects = [None]  # 1-indexed table

    def add_object(data: bytes):
        objects.append(data)
        return len(objects) - 1

    font_id = add_object(b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>')
    pages_id = add_object(b'')
    page_ids = []

    for chunk in chunks:
        y = 810
        commands = []
        for idx, text_line in enumerate(chunk):
            font_size = 14 if idx == 0 else 10
            escaped = _escape_text(text_line)
            commands.append(f'BT /F1 {font_size} Tf 45 {y} Td ({escaped}) Tj ET')
            y -= 18
        stream = '\n'.join(commands).encode('latin-1', errors='replace')
        content_id = add_object(
            f'<< /Length {len(stream)} >>\nstream\n'.encode('latin-1')
            + stream
            + b'\nendstream'
        )
        page_id = add_object(
            (
                f'<< /Type /Page /Parent {pages_id} 0 R '
                f'/MediaBox [0 0 595 842] '
                f'/Resources << /Font << /F1 {font_id} 0 R >> >> '
                f'/Contents {content_id} 0 R >>'
            ).encode('latin-1')
        )
        page_ids.append(page_id)

    kids = ' '.join(f'{item} 0 R' for item in page_ids)
    objects[pages_id] = f'<< /Type /Pages /Kids [{kids}] /Count {len(page_ids)} >>'.encode('latin-1')
    catalog_id = add_object(f'<< /Type /Catalog /Pages {pages_id} 0 R >>'.encode('latin-1'))

    output = bytearray(b'%PDF-1.4\n%\xe2\xe3\xcf\xd3\n')
    offsets = [0]
    for obj_id, obj_data in enumerate(objects[1:], start=1):
        offsets.append(len(output))
        output.extend(f'{obj_id} 0 obj\n'.encode('latin-1'))
        output.extend(obj_data)
        output.extend(b'\nendobj\n')

    xref_offset = len(output)
    output.extend(f'xref\n0 {len(objects)}\n'.encode('latin-1'))
    output.extend(b'0000000000 65535 f \n')
    for offset in offsets[1:]:
        output.extend(f'{offset:010d} 00000 n \n'.encode('latin-1'))

    output.extend(
        (
            f'trailer\n<< /Size {len(objects)} /Root {catalog_id} 0 R >>\n'
            f'startxref\n{xref_offset}\n%%EOF'
        ).encode('latin-1')
    )
    return bytes(output)
