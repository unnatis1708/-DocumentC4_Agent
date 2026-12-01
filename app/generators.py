## Purpose: Create C4 diagram text and a Markdown architecture report.
import re


## Escape values so they display safely inside Markdown table cells.
def escape_markdown_cell(value):
    return str(value).replace('|', '\\|').replace('\n', ' ')


## Quote and clean text before placing it in Mermaid statements.
def quote_mermaid_text(text):
    escaped_text = re.sub(r'["\\\r\n\x00-\x1f]', ' ', text)
    return '"' + escaped_text + '"'


## Turn reviewed nodes and relationships into context/container diagrams.
def diagrams(review):
    diagram_sources = []
    mermaid_node_types = {
        'person': 'Person',
        'system': 'System',
        'external_system': 'System_Ext',
        'container': 'Container',
        'database': 'ContainerDb',
    }

    for diagram_type, diagram_header in (
        ('context', 'C4Context'),
        ('container', 'C4Container'),
    ):
        diagram_data = review[diagram_type]
        diagram_lines = [diagram_header]
        internal_node_definitions = []

        for node in diagram_data['nodes']:
            node_arguments = [
                node['id'],
                quote_mermaid_text(node['name']),
            ]
            if node['kind'] in ('container', 'database'):
                node_arguments.append(quote_mermaid_text(''))

            evidence_text = 'Evidence: ' + ', '.join(node['fact_ids'])
            node_arguments.append(quote_mermaid_text(evidence_text))
            node_definition = (
                f"{mermaid_node_types[node['kind']]}"
                f"({', '.join(node_arguments)})"
            )

            is_internal_container = (
                diagram_type == 'container'
                and node['kind'] in ('container', 'database')
            )
            if is_internal_container:
                internal_node_definitions.append(node_definition)
            else:
                diagram_lines.append(node_definition)

        if internal_node_definitions:
            system_boundary = (
                'System_Boundary(review_boundary, '
                + quote_mermaid_text(review['system']['name'])
                + ') {'
            )
            diagram_lines.append(system_boundary)
            diagram_lines.extend(
                '  ' + node_definition
                for node_definition in internal_node_definitions
            )
            diagram_lines.append('}')

        for relationship in diagram_data['relationships']:
            diagram_lines.append(
                f"Rel({relationship['source']}, "
                f"{relationship['target']}, "
                f"{quote_mermaid_text(relationship['label'])})"
            )

        diagram_sources.append('\n'.join(diagram_lines) + '\n')

    return diagram_sources


## Build a readable Markdown report from the review and assessment.
def report(review, assessment):
    metadata = assessment['metadata']
    finding_statuses = {
        finding['status'] for finding in review['findings']
    }

    if 'conflict' in finding_statuses:
        overall_status = 'gaps_identified'
    elif 'insufficient_evidence' in finding_statuses or not finding_statuses:
        overall_status = 'insufficient_evidence'
    else:
        overall_status = 'aligned'

    report_lines = [
        '# Architecture Review',
        '## 1. Review Overview',
        f"- Architecture document: {metadata['architecture_document']}",
        f"- Standards document: {metadata['standards_document']}",
        (
            '- Input assessment status: '
            f"{assessment['assessment_summary']['status']}"
        ),
        f'- Overall review status: {overall_status}',
        '## 2. Architecture Summary',
    ]

    for summary_item in review['summary']:
        evidence_ids = ', '.join(summary_item['fact_ids'])
        report_lines.append(
            f"- {summary_item['text']} ({evidence_ids})"
        )

    ## Add a consistently formatted table to the report.
    def append_markdown_table(headers, rows):
        report_lines.append('| ' + ' | '.join(headers) + ' |')
        separator = ['---'] * len(headers)
        report_lines.append('| ' + ' | '.join(separator) + ' |')
        for row in rows:
            escaped_cells = [escape_markdown_cell(value) for value in row]
            report_lines.append('| ' + ' | '.join(escaped_cells) + ' |')

    ## Show documented data flows and their supporting facts.
    report_lines.append('## 3. Key Data Flows')
    flow_rows = [
        (
            flow['source'],
            flow['processing'],
            flow['target'],
            ', '.join(flow['fact_ids']),
        )
        for flow in review['flows']
    ]
    append_markdown_table(
        ['Source', 'Processing', 'Destination', 'Evidence'],
        flow_rows,
    )

    ## Summarize findings, evidence, and recommendations.
    report_lines.append('## 4. Architecture Findings')
    finding_rows = []
    for finding in review['findings']:
        evidence_ids = ', '.join(
            finding['fact_ids'] + finding['gap_ids']
        )
        evidence_details = (
            evidence_ids
            + '; '
            + finding['standard_location']
            + ': '
            + finding['standard_excerpt']
        )
        finding_rows.append(
            (
                finding['id'],
                finding['standard_id'],
                finding['status'],
                finding['finding'],
                evidence_details,
                finding['recommendation'],
            )
        )
    append_markdown_table(
        ['ID', 'Standard', 'Status', 'Finding', 'Evidence', 'Recommendation'],
        finding_rows,
    )

    ## Point readers to diagrams and explain their limitations.
    report_lines.extend([
        '## 5. C4 Architecture Diagrams',
        '- System Context: `architecture.mmd`',
        '- Container: `architecture_container.mmd`',
        '- Limitations:',
    ])
    report_lines.extend(
        '  - ' + limitation for limitation in review['limitations']
    )

    ## List open questions and finish with an index of source excerpts.
    report_lines.append('## 6. Open Questions and Uncertainties')
    gap_descriptions = {
        gap['gap_id']: gap['description']
        for gap in assessment['missing_details']
    }
    question_rows = [
        (
            question['gap_id'],
            question['question'],
            gap_descriptions[question['gap_id']],
        )
        for question in assessment['clarifying_questions']
    ]
    append_markdown_table(
        ['Gap ID', 'Question', 'Review limitation'],
        question_rows,
    )

    report_lines.extend([
        '## 7. Conclusion',
        (
            f'Overall status: {overall_status}. Resolve open questions '
            'and review the recommendations above.'
        ),
        '## Evidence Index',
    ])
    for fact in assessment['extracted_facts']:
        for evidence in fact['evidence']:
            report_lines.append(
                f"- {fact['fact_id']} — {evidence['location']}: "
                f"{evidence['excerpt']}"
            )

    return '\n\n'.join(report_lines) + '\n'
