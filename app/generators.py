import re

def clean(s):
    return str(s).replace('|','\\|').replace('\n',' ')

def quote(s):
    return '"'+re.sub(r'["\\\r\n\x00-\x1f]', ' ',s)+'"'

def diagrams(review):
    results=[]
    for key, header in [('context','C4Context'),('container','C4Container')]:
        d=review[key]; lines=[header]; internal=[]
        kinds={'person':'Person','system':'System','external_system':'System_Ext','container':'Container','database':'ContainerDb'}
        for n in d['nodes']:
            args=[n['id'],quote(n['name'])]
            if n['kind'] in ('container','database'): args.append(quote(''))
            args.append(quote('Evidence: '+', '.join(n['fact_ids'])))
            line=f"{kinds[n['kind']]}({', '.join(args)})"
            if key=='container' and n['kind'] in ('container','database'): internal.append(line)
            else: lines.append(line)
        if internal: lines += ['System_Boundary(review_boundary, '+quote(review['system']['name'])+') {']+['  '+x for x in internal]+['}']
        for e in d['relationships']: lines.append(f"Rel({e['source']}, {e['target']}, {quote(e['label'])})")
        results.append('\n'.join(lines)+'\n')
    return results

def report(review, assessment):
    m=assessment['metadata']; statuses={f['status'] for f in review['findings']}; status='gaps_identified' if 'conflict' in statuses else 'insufficient_evidence' if 'insufficient_evidence' in statuses or not statuses else 'aligned'
    lines=['# Architecture Review','## 1. Review Overview',f"- Architecture document: {m['architecture_document']}",f"- Standards document: {m['standards_document']}",f"- Input assessment status: {assessment['assessment_summary']['status']}",f'- Overall review status: {status}','## 2. Architecture Summary']
    lines += [f"- {r['text']} ({', '.join(r['fact_ids'])})" for r in review['summary']]
    def table(headers, rows):
        lines.extend(['| '+' | '.join(headers)+' |','| '+' | '.join(['---']*len(headers))+' |']); lines.extend('| '+' | '.join(map(clean,row))+' |' for row in rows)
    lines.append('## 3. Key Data Flows'); table(['Source','Processing','Destination','Evidence'],[(r['source'],r['processing'],r['target'],', '.join(r['fact_ids'])) for r in review['flows']])
    lines.append('## 4. Architecture Findings'); table(['ID','Standard','Status','Finding','Evidence','Recommendation'],[(r['id'],r['standard_id'],r['status'],r['finding'],', '.join(r['fact_ids']+r['gap_ids'])+'; '+r['standard_location']+': '+r['standard_excerpt'],r['recommendation']) for r in review['findings']])
    lines += ['## 5. C4 Architecture Diagrams','- System Context: `architecture.mmd`','- Container: `architecture_container.mmd`','- Limitations:']+['  - '+x for x in review['limitations']]
    lines.append('## 6. Open Questions and Uncertainties'); gaps={g['gap_id']:g['description'] for g in assessment['missing_details']}; table(['Gap ID','Question','Review limitation'],[(q['gap_id'],q['question'],gaps[q['gap_id']]) for q in assessment['clarifying_questions']]); lines += ['## 7. Conclusion',f'Overall status: {status}. Resolve open questions and review the recommendations above.','## Evidence Index']
    for f in assessment['extracted_facts']:
        for e in f['evidence']: lines.append(f"- {f['fact_id']} — {e['location']}: {e['excerpt']}")
    return '\n\n'.join(lines)+'\n'
