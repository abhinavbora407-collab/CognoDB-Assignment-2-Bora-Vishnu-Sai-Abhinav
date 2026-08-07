# OmniMed Graph — Clinical Patient Care & Epidemiological Intelligence Platform

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-green.svg)](https://www.python.org/)
[![Graph DB](https://img.shields.io/badge/Database-CognoDB%20Cloud%20%2F%20Bolt-purple.svg)]()
[![Framework](https://img.shields.io/badge/Stack-Flask%20%7C%20Neo4j%20Driver-cyan.svg)]()

**OmniMed Graph** is a full-stack, clinical graph intelligence platform backed by **CognoDB Cloud** (via the official Neo4j Python driver over the Bolt protocol). It empowers physicians, clinical pharmacologists, and public health epidemiologists to analyze complex patient care pathways, detect multi-hop adverse drug-drug contraindications (polypharmacy alerts), and trace 1..5 hop disease transmission vectors during hospital outbreaks.

---

## 📌 Table of Contents
- [1. Use Case Overview](#1-use-case-overview)
- [2. Why a Graph Database?](#2-why-a-graph-database)
- [3. Graph Data Model](#3-graph-data-model)
- [4. Core Parameterized Cypher Queries](#4-core-parameterized-cypher-queries)
- [5. Application Architecture & UX](#5-application-architecture--ux)
- [6. Setup & Execution Guide](#6-setup--execution-guide)
- [7. Engineering Best Practices](#7-engineering-best-practices)

---

## 1. Use Case Overview

Modern medical care is highly decentralized. High-risk elderly patients with chronic comorbidities (e.g., Atrial Fibrillation, Type 2 Diabetes, Chronic Kidney Disease) often receive prescriptions from multiple specialists (Cardiologists, Nephrologists, Primary Care Physicians) operating across separate health systems.

When a specialist prescribes a new medication (e.g., Paxlovid antiviral), detecting multi-hop adverse drug interactions with existing prescriptions (e.g., Warfarin blood thinners) requires traversing the patient's entire clinical network. Furthermore, during airborne hospital outbreaks (e.g., SARS-Cov-3), tracing secondary and tertiary patient/physician exposure paths across regional care centers requires multi-hop network analysis.

**OmniMed Graph** unifies patient diagnoses, specialist prescriptions, hospital admissions, drug-drug contraindications, and pathogen outbreak risks into an integrated clinical knowledge graph.

---

## 2. Why a Graph Database?

### The Relational SQL Limitation
In a traditional relational database (RDBMS), detecting polypharmacy contraindications or contact exposure paths requires recursive Common Table Expressions (CTEs) or deep `JOIN` operations across multiple tables (`patients`, `diagnoses`, `prescriptions`, `medications`, `drug_interactions`, `admissions`, `doctors`, `facilities`, `outbreak_exposures`).

As care path depth increases (3 to 5 hops):
1. **Exponential Performance Degradation**: SQL `JOIN` performance drops exponentially ($O(N^k)$) as prescription count grows.
2. **Brittle SQL Code**: Writing multi-hop recursive JOINs to discover contraindications across N prescribed medications requires unmaintainable SQL queries.
3. **Rigid Schema Evolution**: Adding clinical attributes (e.g., `black_box_warning`, `contraindication_score`, `containment_level`) requires altering multiple relational junction tables.

### The Graph Database Advantage
With **CognoDB Cloud** and **Cypher**:
1. **Index-Free Adjacency**: Traversal from a patient to prescribed medications and adverse interaction targets follows direct memory pointers in $O(k)$ linear time.
2. **Expressive Multi-Hop Cypher**: A multi-hop polypharmacy contraindication scan is written cleanly in a single line of Cypher:
   ```cypher
   MATCH (p:Patient {id: $patient_id})-[:PRESCRIBED]->(m1:Medication)-[r:INTERACTS_WITH]->(m2:Medication)<-[:PRESCRIBED]-(p)
   RETURN p.name AS patient, m1.name AS drug1, m2.name AS drug2, r.severity AS risk, r.contraindication_score AS score
   ORDER BY score DESC
   ```
3. **Natural Domain Alignment**: Nodes represent clinical entities (`Patient`, `Condition`, `Medication`, `Doctor`, `Facility`, `OutbreakRisk`), and relationships explicitly define care connections (`DIAGNOSED_WITH`, `PRESCRIBED`, `TREATED_BY`, `ADMITTED_TO`, `INTERACTS_WITH`, `EXPOSED_TO`).

---

## 3. Graph Data Model

### Node Labels
- `Patient`: Individuals receiving medical care (`id`, `name`, `age`, `blood_type`, `risk_level`).
- `Condition`: Medical diagnoses & ICD-10 codes (`id`, `name`, `icd10_code`, `severity`).
- `Medication`: Pharmaceuticals & drug classes (`id`, `name`, `class`, `black_box_warning`).
- `Doctor`: Healthcare specialists (`id`, `name`, `specialty`, `hospital_affiliation`).
- `Facility`: Hospitals, clinics, and quarantine units (`id`, `name`, `facility_type`, `city`, `containment_level`).
- `OutbreakRisk`: Infectious pathogens & alert levels (`id`, `pathogen_type`, `contagion_rate`, `alert_level`).

### Relationship Types
- `(:Patient)-[:DIAGNOSED_WITH]->(:Condition)`
- `(:Patient)-[:PRESCRIBED]->(:Medication)`
- `(:Patient)-[:TREATED_BY]->(:Doctor)`
- `(:Patient)-[:ADMITTED_TO]->(:Facility)`
- `(:Medication)-[:INTERACTS_WITH]->(:Medication)`
- `(:Facility)-[:EXPOSED_TO]->(:OutbreakRisk)`

### Mermaid Diagram
```mermaid
graph TD
    P1["Patient: Eleanor Vance (Age 68)"] -->|"DIAGNOSED_WITH"| C1["Condition: Atrial Fibrillation"]
    P1 -->|"PRESCRIBED"| M1["Medication: Warfarin Sodium"]
    P1 -->|"PRESCRIBED"| M2["Medication: Aspirin 81mg"]
    P1 -->|"TREATED_BY"| D1["Doctor: Dr. Aris Thorne (Cardiology)"]
    P1 -->|"ADMITTED_TO"| F1["Facility: Metropolitan Heart ICU"]
    
    M1 -->|"INTERACTS_WITH (Severe Bleeding)"| M2
    F1 -->|"EXPOSED_TO"| R1["OutbreakRisk: SARS-Cov-3 Airborne"]
```

---

## 4. Core Parameterized Cypher Queries

All database queries in OmniMed Graph use **parameterized Cypher** via the official Neo4j Python driver to guarantee query plan caching and zero injection vulnerability.

### 1. Polypharmacy Adverse Drug Contraindication Search
Scans a patient's prescription graph for multi-drug interactions across specialty prescriptions.
```cypher
MATCH (p:Patient {id: $patient_id})-[:PRESCRIBED]->(m1:Medication)-[r:INTERACTS_WITH]->(m2:Medication)<-[:PRESCRIBED]-(p)
RETURN p.name AS patient, m1.name AS drug1, m2.name AS drug2, r.severity AS risk, r.contraindication_score AS score
ORDER BY score DESC
```

### 2. Epidemiological Contact Tracing & Exposure Chain (1..5 Hops)
Traces patients, healthcare specialists, and care facilities downstream from a high-contagion outbreak.
```cypher
MATCH path = (r:OutbreakRisk {id: $risk_id})<-[:EXPOSED_TO]-(f:Facility)<-[:ADMITTED_TO]-(p:Patient)-[:TREATED_BY|PRESCRIBED*1..4]->(contact)
RETURN contact.name AS exposed_entity, labels(contact)[0] AS type, length(path) AS exposure_distance
ORDER BY exposure_distance ASC
```

### 3. High-Risk Polypharmacy Patient Discovery
Identifies elderly chronic patients ($\text{age} \ge 65$) receiving 3 or more concurrent prescriptions.
```cypher
MATCH (p:Patient)-[:PRESCRIBED]->(m:Medication)
WHERE p.age >= 65
WITH p, count(m) AS rx_count, collect(m.name) AS medications
WHERE rx_count >= 3
RETURN p.name AS patient, p.age AS age, rx_count, medications
```

---

## 5. Application Architecture & UX

OmniMed Graph features a glassmorphism single-page web application:

- **Interactive Clinical Canvas Graph**: Renders the complete patient care network topology with color-coded nodes and click-to-inspect properties.
- **Polypharmacy Risk Checker**: Evaluates real-time adverse drug-drug interactions for selected patients.
- **Epidemic Contact Tracing Simulator**: Computes multi-hop exposure paths during facility outbreak events.
- **Parameterized Cypher Explorer**: Displays syntax-highlighted Cypher queries used by the application.
- **Resilient Fallback Mode**: Automatically operates via an in-memory mock clinical engine if database credentials are not set.

---

## 6. Setup & Execution Guide

### Prerequisites
- Python 3.10 or higher
- CognoDB Cloud Account ([https://console.cognodb.com](https://console.cognodb.com))

### Quickstart

```bash
# 1. Clone the repository
git clone https://github.com/abhinavbora407-collab/CognoDB-Assignment-2-Bora-Vishnu-Sai-Abhinav.git
cd CognoDB-Assignment-2-Bora-Vishnu-Sai-Abhinav

# 2. Install dependencies
python -m pip install -r requirements.txt

# 3. Configure environment credentials
cp .env.example .env
# Edit .env with your COGNODB_URI and COGNODB_PASSWORD

# 4. Seed the database with clinical sample data
python seed_data.py

# 5. Start the application server
python app.py
```

Open your browser at `http://localhost:5000` to explore the interactive application!

---

## 7. Engineering Best Practices

- **Zero Credential Leakage**: Connection details (`COGNODB_URI`, `COGNODB_PASSWORD`) are loaded strictly from `.env` environment variables and git-ignored.
- **Strict Query Parameterization**: All queries use driver parameters (`$patient_id`, `$risk_id`) rather than string concatenation.
- **Graceful Error Handling**: Resilient connection wrapper handles connection pools and network dropouts cleanly.

---

### 📩 Submission Details
- **Candidate**: Bora Vishnu Sai Abhinav
- **Repository**: [CognoDB-Assignment-2-Bora-Vishnu-Sai-Abhinav](https://github.com/abhinavbora407-collab/CognoDB-Assignment-2-Bora-Vishnu-Sai-Abhinav)
- **Target Submission Email**: hr@wexa.ai