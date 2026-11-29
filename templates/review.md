# Architecture Review

## 1. Review Overview

- **Architecture document:** {{architecture_document}}
- **Standards document:** {{standards_document}}
- **Input assessment status:** {{sufficient | needs_clarification}}
- **Overall review status:** {{aligned | gaps_identified | insufficient_evidence}}

## 2. Architecture Summary

{{Brief description of the system, its purpose, boundaries, major components and integrations. Reference supporting fact IDs.}}

## 3. Key Data Flows

| Source | Processing / Integration | Destination | Evidence (Fact IDs) |
|---|---|---|---|
| {{source}} | {{documented processing}} | {{destination}} | {{fact_ids}} |

## 4. Architecture Findings

| Finding ID | Standard reference | Status | Finding | Supporting evidence | Recommendation |
|---|---|---|---|---|---|
| {{R001}} | {{standard ID or section}} | {{aligned / conflict / insufficient_evidence / not_applicable}} | {{evidence-based observation}} | {{fact IDs, gap IDs and source locations as applicable}} | {{action or None}} |

## 5. C4 Architecture Diagrams

- **System Context:** {{documented system boundary, users and external systems}}
- **Container:** {{documented applications, data stores and relationships}}
- **Diagram file:** `architecture.mmd`
- **Limitations:** {{unknown boundaries, technologies or relationships omitted from diagrams}}

## 6. Open Questions and Uncertainties

| Gap ID | Clarifying question | Impact on architecture review |
|---|---|---|
| {{gap_id}} | {{question from input assessment}} | {{review limitation}} |

## 7. Conclusion

{{Concise summary of documented strengths, confirmed conflicts, unresolved information and recommended next steps.}}
