## Purpose: Split Markdown and text files into named document sections.
from pathlib import Path


def load_document(path: Path) -> dict[str, str]:
    ## Check the file type and make sure it contains text.
    if path.suffix.lower() not in {'.md', '.txt'}:
        raise ValueError(
            'Only Markdown and text inputs are supported in this version')

    document_text = path.read_text(encoding='utf-8')
    if not document_text.strip():
        raise ValueError('Empty document')

    document_sections = {}
    current_heading = 'Introduction'
    section_lines = []

    ## Save each section when the next Markdown heading appears.
    for source_line in document_text.splitlines():
        is_heading = (
            source_line.startswith('#')
            and source_line.lstrip('#').startswith(' ')
        )
        if is_heading:
            ## Save the previous section before starting the new one.
            section_text = '\n'.join(section_lines)
            if section_lines and section_text.strip():
                section_name = (
                    f'S{len(document_sections) + 1}: {current_heading}'
                )
                document_sections[section_name] = section_text

            current_heading = source_line.lstrip('#').strip()
            section_lines = [source_line]
        else:
            section_lines.append(source_line)

    ## Keep the final section after all input lines have been read.
    section_text = '\n'.join(section_lines)
    if section_text.strip():
        section_name = f'S{len(document_sections) + 1}: {current_heading}'
        document_sections[section_name] = section_text

    return document_sections
