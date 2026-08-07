# NexusTrace — Global Supply Chain Knowledge Graph & Risk Intelligence

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-green.svg)](https://www.python.org/)
[![Graph DB](https://img.shields.io/badge/Database-CognoDB%20Cloud%20%2F%20Bolt-purple.svg)]()
[![Framework](https://img.shields.io/badge/Stack-Flask%20%7C%20Neo4j%20Driver-orange.svg)]()

**NexusTrace** is a full-stack, graph-native supply chain risk intelligence application backed by **CognoDB Cloud** (via the official Neo4j driver over the Bolt protocol). It enables supply chain architects, engineers, and risk officers to model multi-tier dependencies, discover hidden single-point-of-failure (SPOF) bottlenecks, and run instant downstream blast-radius simulations during global trade or climate disruptions.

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

Modern manufacturing (such as Electric Vehicles, Aerospace Avionics, and Medical Devices) relies on intricate supply networks spanning Tier-1, Tier-2, and Tier-3 suppliers across multiple continents. When a Tier-3 silicon wafer supplier in Taiwan experiences a factory fire or geopolitical tension, traditional inventory software struggles to identify which finished products 4 hops downstream will face assembly line shutdowns months later.

**NexusTrace** solves this problem by mapping products, subassemblies, suppliers, fabrication plants, and geopolitical risk factors into an interconnected knowledge graph.

---

## 2. Why a Graph Database?

### The Relational SQL Limitation
In a traditional relational database (RDBMS), modeling multi-tier assemblies requires recursive Common Table Expressions (CTEs) or deep `JOIN` operations across multiple tables (`products`, `components`, `bom_line_items`, `suppliers`, `supplier_facilities`, `facilities_risks`). 

As supply chain depth increases (4 to 6 hops):
1. **Computational Cost**: SQL `JOIN`s explode exponentially in runtime ($O(N^k)$ where $k$ is hop depth).
2. **Code Complexity**: SQL recursive CTE queries become unreadable and brittle to maintain.
3. **Rigid Schema**: Adding new relationship attributes (e.g., `lead_time_days`, `single_source`, `impact_delay_weeks`) requires schema migrations across multiple join tables.

### The Graph Database Advantage
With **CognoDB Cloud** and **Cypher**:
1. **Index-Free Adjacency**: Traversal from a disrupted facility to finished products follows direct memory pointers in $O(k)$ linear time, regardless of graph size.
2. **Expressive Multi-Hop Syntax**: A 4-hop downstream dependency search is written cleanly in a single line of Cypher:
   ```cypher
   MATCH path = (s:Supplier {id: $supplierId})-[r:SUPPLIES|COMPOSED_OF|REQUIRES*1..5]->(p:Product)
   RETURN p.name AS impactedProduct, length(path) AS supply_chain_depth
   ```
3. **Natural Domain Alignment**: Nodes represent physical entities (`Product`, `Component`, `Supplier`, `Facility`, `Risk`), and relationships explicitly define operational dependencies (`REQUIRES`, `COMPOSED_OF`, `SUPPLIES`, `OPERATES`, `EXPOSED_TO`).

---

## 3. Graph Data Model

### Node Labels
- `Product`: Finished goods generated for market (`id`, `name`, `category`, `annual_revenue_usd`).
- `Component`: Subassemblies, microcontrollers, and raw materials (`id`, `name`, `criticality`).
- `Supplier`: Manufacturing partners across supply tiers (`id`, `name`, `tier`, `country`, `reliability_score`).
- `Facility`: Physical fabrication plants and refineries (`id`, `name`, `facility_type`, `city`, `country`).
- `DisruptionRisk`: Regional or climate risk factors (`id`, `risk_type`, `severity`, `probability`).

### Relationship Types
- `(:Product)-[:REQUIRES]->(:Component)`
- `(:Component)-[:COMPOSED_OF]->(:Component)`
- `(:Supplier)-[:SUPPLIES]->(:Component)`
- `(:Supplier)-[:OPERATES]->(:Facility)`
- `(:Facility)-[:EXPOSED_TO]->(:DisruptionRisk)`

### Mermaid Diagram
```mermaid
graph TD
    P["Product: Apex EV Shuttle"] -->|"REQUIRES"| C1["Component: LiDAR Subassembly"]
    P -->|"REQUIRES"| C2["Component: Battery Pack"]
    C1 -->|"COMPOSED_OF"| C3["Component: 32-Bit MCU"]
    C3 -->|"COMPOSED_OF"| C4["Component: 300mm Silicon Wafer"]
    
    S1["Supplier: MicroSil Foundry"] -->|"SUPPLIES (Single Source)"| C3
    S1 -->|"SUPPLIES"| C4
    S1 -->|"OPERATES"| F1["Facility: Hsinchu Fab 4"]
    
    F1 -->|"EXPOSED_TO"| R1["DisruptionRisk: Geopolitical Strait Tension"]
```

---

## 4. Core Parameterized Cypher Queries

All database interactions in NexusTrace utilize **parameterized Cypher queries** via the official Neo4j Python driver to ensure query plan caching, optimal execution, and zero SQL/Cypher injection vulnerability.

### 1. Multi-Hop Downstream Blast Radius Traversal (1..5 Hops)
Traces all downstream components and finished products affected when a supplier or facility experiences disruption.
```cypher
MATCH path = (s {id: $node_id})-[r:SUPPLIES|OPERATES|EXPOSED_TO|COMPOSED_OF|REQUIRES*1..5]->(impacted)
RETURN impacted.id AS id, labels(impacted)[0] AS label, impacted.name AS name, length(path) AS distance
ORDER BY distance ASC
```

### 2. Single Point of Failure (SPOF) Detection
Discovers critical suppliers providing single-sourced components (`single_source = true`) across active product lines.
```cypher
MATCH (s:Supplier)-[r:SUPPLIES]->(c:Component)<-[:REQUIRES|COMPOSED_OF*1..3]-(p:Product)
WHERE r.single_source = true
RETURN s.name AS supplier, s.country AS country, c.name AS bottleneck_component, count(distinct p) AS impacted_products
ORDER BY impacted_products DESC
```

### 3. High-Severity Climate & Geopolitical Risk Exposure Path
Identifies products connected to facilities located in high-risk zones facing severe climate or political threats.
```cypher
MATCH (p:Product)-[:REQUIRES|COMPOSED_OF*1..4]->(c:Component)<-[:SUPPLIES]-(s:Supplier)-[:OPERATES]->(f:Facility)-[:EXPOSED_TO]->(r:DisruptionRisk)
WHERE r.severity IN ['High', 'Critical']
RETURN p.name AS product, f.city AS facility_city, r.risk_type AS risk
LIMIT 10
```

---

## 5. Application Architecture & UX

NexusTrace features a modern single-page web interface built with a glassmorphism design system, interactive canvas rendering, and dark mode typography:

- **Interactive Canvas Graph Visualizer**: Renders the complete supply chain network topology with node selection and inspection.
- **Blast Radius Simulator**: Interactive trigger selector running multi-hop Cypher traversals in real time.
- **SPOF Scanner**: Highlights high-risk bottleneck suppliers.
- **Cypher Query Inspector**: Live code viewer displaying the exact parameterized Cypher executed for each view.
- **Resilient Fallback Mode**: If database credentials are not supplied, the app automatically switches to an in-memory mock engine to remain 100% functional.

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
# Edit .env with your CognoDB Cloud URI & Password

# 4. Seed the database with sample supply chain data
python seed_data.py

# 5. Start the application server
python app.py
```

Open your browser at `http://localhost:5000` to explore the interactive application!

---

## 7. Engineering Best Practices

- **Zero Credential Leakage**: Connection details (`COGNODB_URI`, `COGNODB_PASSWORD`) are loaded strictly from `.env` environment variables and git-ignored.
- **Strict Query Parameterization**: All queries use driver parameters (`$node_id`, `$supplierId`) rather than string concatenation.
- **Graceful Error Handling**: Resilient connection wrapper handles connection pools and network dropouts cleanly.

---

### 📩 Submission Details
- **Candidate**: Bora Vishnu Sai Abhinav
- **Repository**: [CognoDB-Assignment-2-Bora-Vishnu-Sai-Abhinav](https://github.com/abhinavbora407-collab/CognoDB-Assignment-2-Bora-Vishnu-Sai-Abhinav)
- **Target Submission Email**: hr@wexa.ai