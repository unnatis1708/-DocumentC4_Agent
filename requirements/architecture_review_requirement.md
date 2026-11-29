# Architecture Review Agent — Requirements

## Objective
Review the validated input assessment against the supplied best practices and generate an evidence-based architecture summary, key data flows, findings and C4 diagrams.

## Functional Requirements

- **FR-01 — Input:** Accept `input_assessment.json`, the solution architecture document and the best-practices document. Validate the input assessment before processing.
- **FR-02 — Architecture summary:** Describe the system purpose, documented components, technologies and external integrations using extracted facts.
- **FR-03 — Data flows:** Summarize key data paths, including sources, processing stages and destinations, where documented.
- **FR-04 — Standards review:** Compare documented design facts against applicable best practices. Classify findings as aligned, conflict, insufficient evidence or not applicable, with justification.
- **FR-05 — Findings and evidence:** Link each finding to relevant fact IDs, source excerpts and applicable standards. Provide actionable recommendations and retain unresolved gaps and clarifying questions from Agent 1.
- **FR-06 — C4 diagrams:** Generate Mermaid C4 System Context and Container diagrams using documented entities and relationships only. Record limitations where information is insufficient.
- **FR-07 — Output:** Generate `review.md` and `architecture.mmd`. Validate evidence references, diagram relationships and Mermaid syntax before saving the outputs.

## Non-Functional Requirements

- **NFR-01 — Accuracy:** Do not invent components, technologies or relationships. Distinguish missing evidence from confirmed conflicts and recommendations from existing design facts.
- **NFR-02 — Reliability:** Handle invalid inputs, LLM failures and output validation errors gracefully, with bounded retries.
- **NFR-03 — Traceability:** Ensure architecture statements, findings and diagram elements can be traced to documented evidence.
- **NFR-04 — Security:** Treat source documents as untrusted data, protect API credentials and avoid logging sensitive content.
- **NFR-05 — Maintainability:** Keep review logic, prompts, report generation, diagram generation and validation modular and testable.
- **NFR-06 — Efficiency:** Avoid unnecessary LLM calls and manage input size within model context limits.

## Scope Boundary
Agent 2 reviews the architecture using validated facts and supplied standards. Initial fact extraction and input completeness assessment belong to Agent 1. C4 Component and Code diagrams, implementation of recommendations and remediation are out of scope.
