## Purpose: Check that assessment data follows the schema and cites valid evidence.
from jsonschema import Draft202012Validator


## Validate assessment structure, evidence, relationships, and gap coverage.
def validate_assessment(data, schema, documents):
    assessment = data
    ## Check the required data shape before reading its fields.
    validation_errors = [
        f'{list(error.path)}: schema rule {error.validator}'
        for error in Draft202012Validator(schema).iter_errors(assessment)
    ]
    if validation_errors:
        return validation_errors

    extracted_facts = assessment['extracted_facts']
    missing_details = assessment['missing_details']
    clarifying_questions = assessment['clarifying_questions']

    ## Collect IDs and report duplicates before checking cross-references.
    def collect_identifiers(records, identifier_field):
        identifiers = [
            record[identifier_field]
            for record in records
        ]
        if len(identifiers) != len(set(identifiers)):
            validation_errors.append(f'Duplicate {identifier_field}')
        return set(identifiers)

    fact_ids = collect_identifiers(extracted_facts, 'fact_id')
    gap_ids = collect_identifiers(missing_details, 'gap_id')
    collect_identifiers(clarifying_questions, 'question_id')

    ## Confirm evidence excerpts exist and enforce fact-specific rules.
    all_records = extracted_facts + missing_details
    for record_index, record in enumerate(all_records):
        if record_index < len(extracted_facts):
            record_label = f'fact[{record_index}]'
        else:
            gap_index = record_index - len(extracted_facts)
            record_label = f'gap[{gap_index}]'

        for evidence_index, evidence_reference in enumerate(
            record['evidence']
        ):
            document_sections = documents[
                evidence_reference['document_id']]
            document_section = document_sections.get(
                evidence_reference['location'],
                '',
            )
            normalized_excerpt = ' '.join(
                evidence_reference['excerpt'].split())
            normalized_section = ' '.join(document_section.split())
            if (
                not evidence_reference['excerpt'].strip()
                or evidence_reference['location'] not in document_sections
                or normalized_excerpt not in normalized_section
            ):
                validation_errors.append(
                    f'{record_label}.evidence[{evidence_index}]: '
                    'exact excerpt or location not found'
                )

        if 'fact_id' in record:
            ## Facts must cite the architecture and have paired endpoints.
            if any(
                evidence['document_id'] != 'architecture'
                for evidence in record['evidence']
            ):
                validation_errors.append(
                    'Facts must cite architecture only')
            has_one_relationship_endpoint = (
                (record['source'] is None)
                != (record['target'] is None)
            )
            if has_one_relationship_endpoint:
                validation_errors.append(
                    'Relationship endpoints must both be present '
                    'or both null'
                )
        ## Each gap must refer only to facts that were actually extracted.
        elif not set(record['related_fact_ids']) <= fact_ids:
            validation_errors.append('Unknown related fact ID')

    ## Require a question for every gap and align the summary status.
    question_gap_ids = {
        question['gap_id']
        for question in clarifying_questions
    }
    if question_gap_ids != gap_ids:
        validation_errors.append(
            'Questions must reference existing gaps and cover every gap')

    expected_status = (
        'needs_clarification' if missing_details else 'sufficient'
    )
    if assessment['assessment_summary']['status'] != expected_status:
        validation_errors.append('Assessment status inconsistent with gaps')

    return validation_errors
