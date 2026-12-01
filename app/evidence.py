"""Resolve model-selected source line IDs to exact original text."""

import re


## Create IDs for each non-empty line in the input documents.
def catalog(documents):
    evidence_entries = {}

    for document_id, sections in documents.items():
        document_prefix = 'A' if document_id == 'architecture' else 'B'
        for location, section_text in sections.items():
            for source_line in section_text.splitlines():
                if source_line.strip():
                    evidence_id = (
                        f'{document_prefix}{len(evidence_entries) + 1:04d}'
                    )
                    evidence_entries[evidence_id] = {
                        'document_id': document_id,
                        'location': location,
                        'excerpt': source_line,
                    }

    return evidence_entries


## Replace selected assessment IDs with their original source text.
def hydrate_assessment(data, entries):
    evidence_entries = entries
    records = (
        data.get('extracted_facts', [])
        + data.get('missing_details', [])
    )

    for record in records:
        for evidence_reference in record.get('evidence', []):
            source_entry = evidence_entries.get(
                evidence_reference.get('excerpt'))
            if (
                source_entry
                and source_entry['document_id']
                == evidence_reference.get('document_id')
            ):
                evidence_reference.update(source_entry)

    return data


## Restore the original text and location for each reviewed standard.
def hydrate_standards(data, entries):
    evidence_entries = entries

    for finding in data.get('findings', []):
        source_entry = evidence_entries.get(
            finding.get('standard_excerpt'))
        if source_entry and source_entry['document_id'] == 'standards':
            finding['standard_location'] = source_entry['location']
            finding['standard_excerpt'] = source_entry['excerpt']

        # A unique explicit BP identifier is a deterministic source locator.
        standard_id = finding.get('standard_id', '')
        if re.fullmatch(r'BP-\d+', standard_id):
            matching_entries = [
                evidence_entry
                for evidence_entry in evidence_entries.values()
                if (
                    evidence_entry['document_id'] == 'standards'
                    and re.match(
                        r'^\s*\|\s*'
                        + re.escape(standard_id)
                        + r'\s*\|',
                        evidence_entry['excerpt'],
                    )
                )
            ]
            if len(matching_entries) == 1:
                source_entry = matching_entries[0]
                finding['standard_location'] = source_entry['location']
                finding['standard_excerpt'] = source_entry['excerpt']

    return data
