from pathlib import Path


def load_document(path: Path) -> dict[str, str]:
    if path.suffix.lower() not in {'.md', '.txt'}:
        raise ValueError('Only Markdown and text inputs are supported in this version')
    content = path.read_text(encoding='utf-8')
    if not content.strip():
        raise ValueError('Empty document')
    sections = {}
    heading, lines = 'Introduction', []
    for line in content.splitlines():
        if line.startswith('#') and line.lstrip('#').startswith(' '):
            if lines and '\n'.join(lines).strip():
                sections[f'S{len(sections)+1}: {heading}'] = '\n'.join(lines)
            heading, lines = line.lstrip('#').strip(), [line]
        else:
            lines.append(line)
    if '\n'.join(lines).strip():
        sections[f'S{len(sections)+1}: {heading}'] = '\n'.join(lines)
    return sections
