# Architecture Best Practices — E-commerce Data Platform

## 1. Purpose

This document defines review criteria for the proposed e-commerce data platform. These are recommended assessment standards derived from the architecture's scope, not claims that the existing solution implements them.

## 2. Architecture and Integration Standards

| ID | Requirement |
|---|---|
| BP-01 | Define the system boundary, user roles, external systems, major applications and data stores, including their responsibilities and selected technologies. |
| BP-02 | Document each integration's source, destination, direction, interface or protocol, data format and ingestion frequency. |
| BP-03 | Define streaming delivery guarantees, event schema evolution, duplicate handling, replay and failure recovery. |
| BP-04 | Define batch schedules, incremental loading, retry behavior and idempotency. |
| BP-05 | Document inbound and outbound third-party interfaces, authentication, data contracts and failure handling. |

## 3. Data Processing and Storage Standards

| ID | Requirement |
|---|---|
| BP-06 | Preserve raw source data in Bronze with ingestion metadata and defined retention and replay policies. |
| BP-07 | Define Silver cleansing, validation, deduplication, standardization, enrichment and invalid-record handling. |
| BP-08 | Define Gold business rules, curated datasets, ownership and data quality acceptance criteria. |
| BP-09 | Specify storage and processing technologies, data formats and the movement of data between Medallion layers. |
| BP-10 | Define warehouse loading strategy, dimensional models, refresh frequency and semantic data mart responsibilities. |
| BP-11 | Document consumption interfaces, access permissions and freshness requirements for BI, ML and data science workloads. |

## 4. Cross-Cutting Standards

| ID | Requirement |
|---|---|
| BP-12 | Define data ownership, classification, retention and applicable privacy requirements. |
| BP-13 | Maintain metadata and source-to-consumption data lineage. |
| BP-14 | Enforce least-privilege access, authentication, encryption in transit and at rest, and secure secret management. |
| BP-15 | Identify sensitive customer and payment data and define appropriate masking, access restrictions and applicable compliance controls. |
| BP-16 | Define data quality rules, thresholds, monitoring and alerting for failed checks. |
| BP-17 | Document workflow dependencies, retry policies, failure alerts and operational ownership. |
| BP-18 | Define expected data volumes, throughput, latency, freshness and scalability targets. |
| BP-19 | Define availability, backup and recovery requirements, including recovery time and recovery point objectives where applicable. |

## 5. Review and Evidence Standards

| ID | Requirement |
|---|---|
| BP-20 | Support architecture facts and findings with references to the supplied documents. |
| BP-21 | Record missing, ambiguous or contradictory information explicitly; do not assume undocumented technologies or controls. |
| BP-22 | Produce C4 System Context and Container diagrams using documented system boundaries, actors, applications, data stores and relationships. Record unresolved boundaries rather than inventing them. |

A missing design detail indicates insufficient documentation, not necessarily an implementation failure. The Architecture Review Agent should distinguish documented compliance, documented conflicts, insufficient evidence and non-applicable requirements.
