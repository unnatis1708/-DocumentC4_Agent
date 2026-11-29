from jsonschema import Draft202012Validator


def validate_assessment(data, schema, documents):
    errors = [f'{list(e.path)}: schema rule {e.validator}' for e in Draft202012Validator(schema).iter_errors(data)]
    if errors:
        return errors
    facts, gaps, questions = (data[k] for k in ('extracted_facts','missing_details','clarifying_questions'))
    def ids(rows, key):
        values = [r[key] for r in rows]
        if len(values) != len(set(values)):
            errors.append(f'Duplicate {key}')
        return set(values)
    fids, gids = ids(facts,'fact_id'), ids(gaps,'gap_id')
    ids(questions,'question_id')
    for index, row in enumerate(facts + gaps):
        label = f'fact[{index}]' if index < len(facts) else f'gap[{index-len(facts)}]'
        for j, ev in enumerate(row['evidence']):
            section = documents[ev['document_id']].get(ev['location'], '')
            if not ev['excerpt'].strip() or ev['location'] not in documents[ev['document_id']] or ' '.join(ev['excerpt'].split()) not in ' '.join(section.split()):
                errors.append(f'{label}.evidence[{j}]: exact excerpt or location not found')
        if 'fact_id' in row:
            if any(e['document_id'] != 'architecture' for e in row['evidence']):
                errors.append('Facts must cite architecture only')
            if (row['source'] is None) != (row['target'] is None):
                errors.append('Relationship endpoints must both be present or both null')
        elif not set(row['related_fact_ids']) <= fids:
            errors.append('Unknown related fact ID')
    if {q['gap_id'] for q in questions} != gids:
        errors.append('Questions must reference existing gaps and cover every gap')
    expected = 'needs_clarification' if gaps else 'sufficient'
    if data['assessment_summary']['status'] != expected:
        errors.append('Assessment status inconsistent with gaps')
    return errors
