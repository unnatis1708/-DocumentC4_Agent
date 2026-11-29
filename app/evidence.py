"""Resolve model-selected source line IDs to exact original text."""
import re


def catalog(documents):
    entries = {}
    for document_id, sections in documents.items():
        prefix = 'A' if document_id == 'architecture' else 'B'
        for location, section in sections.items():
            for line in section.splitlines():
                if line.strip():
                    key = f'{prefix}{len(entries)+1:04d}'
                    entries[key] = dict(document_id=document_id, location=location, excerpt=line)
    return entries


def hydrate_assessment(data, entries):
    for row in data.get('extracted_facts', []) + data.get('missing_details', []):
        for ev in row.get('evidence', []):
            selected = entries.get(ev.get('excerpt'))
            if selected and selected['document_id'] == ev.get('document_id'):
                ev.update(selected)
    return data


def hydrate_standards(data, entries):
    for row in data.get('findings', []):
        selected = entries.get(row.get('standard_excerpt'))
        if selected and selected['document_id'] == 'standards':
            row['standard_location'] = selected['location']
            row['standard_excerpt'] = selected['excerpt']
        # A unique explicit BP identifier is a deterministic source locator.
        sid = row.get('standard_id', '')
        if re.fullmatch(r'BP-\d+', sid):
            matches = [e for e in entries.values() if e['document_id'] == 'standards' and re.match(r'^\s*\|\s*'+re.escape(sid)+r'\s*\|', e['excerpt'])]
            if len(matches) == 1:
                row['standard_location'] = matches[0]['location']
                row['standard_excerpt'] = matches[0]['excerpt']
    return data
