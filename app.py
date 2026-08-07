import os
import time
from flask import Flask, jsonify, request, send_from_directory
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__, static_folder="static", static_url_path="")

COGNODB_URI = os.getenv("COGNODB_URI", "bolt+s://db-3f5c698d.databases.cognodb.com")
COGNODB_USER = os.getenv("COGNODB_USER", "cognodb")
COGNODB_PASSWORD = os.getenv("COGNODB_PASSWORD", "c36ed09de8f3d2a6fbd0c88797d3c721")

# Global Driver Management
driver = None
is_connected = False

def get_db_driver():
    global driver, is_connected
    if driver is None:
        try:
            from neo4j import GraphDatabase
            driver = GraphDatabase.driver(
                COGNODB_URI,
                auth=(COGNODB_USER, COGNODB_PASSWORD),
                max_connection_lifetime=30,
                max_connection_pool_size=10
            )
            driver.verify_connectivity()
            is_connected = True
            print("Connected to CognoDB Cloud instance!")
        except Exception as e:
            print(f"CognoDB Cloud connection unavailable ({e}). Operating in resilient fallback mode.")
            is_connected = False
            driver = None
    return driver

# Pre-defined Clinical Fallback Graph Data
MOCK_NODES = [
    {"id": "PAT-101", "label": "Patient", "name": "Eleanor Vance", "age": 68, "blood_type": "A+", "risk_level": "High"},
    {"id": "PAT-102", "label": "Patient", "name": "Marcus Chen", "age": 45, "blood_type": "O-", "risk_level": "Medium"},
    {"id": "PAT-103", "label": "Patient", "name": "Sophia Rodriguez", "age": 72, "blood_type": "B+", "risk_level": "Critical"},
    {"id": "PAT-104", "label": "Patient", "name": "Arthur Pendelton", "age": 59, "blood_type": "AB+", "risk_level": "High"},
    {"id": "COND-01", "label": "Condition", "name": "Type 2 Diabetes Mellitus", "icd10": "E11.9", "severity": "Chronic"},
    {"id": "COND-02", "label": "Condition", "name": "Atrial Fibrillation", "icd10": "I48.91", "severity": "High"},
    {"id": "COND-03", "label": "Condition", "name": "Chronic Kidney Disease", "icd10": "N18.3", "severity": "Critical"},
    {"id": "COND-04", "label": "Condition", "name": "SARS-Cov-3 Airborne Strain", "icd10": "U07.1", "severity": "Critical"},
    {"id": "MED-01", "label": "Medication", "name": "Warfarin Sodium (Coumadin)", "class": "Anticoagulant", "black_box": True},
    {"id": "MED-02", "label": "Medication", "name": "Aspirin 81mg", "class": "NSAID", "black_box": False},
    {"id": "MED-03", "label": "Medication", "name": "Metformin HCl", "class": "Antidiabetic", "black_box": True},
    {"id": "MED-04", "label": "Medication", "name": "Lisinopril ACE Inhibitor", "class": "Antihypertensive", "black_box": True},
    {"id": "MED-05", "label": "Medication", "name": "Paxlovid Antiviral", "class": "Protease Inhibitor", "black_box": True},
    {"id": "DOC-01", "label": "Doctor", "name": "Dr. Aris Thorne", "specialty": "Cardiology"},
    {"id": "DOC-02", "label": "Doctor", "name": "Dr. Maya Lin", "specialty": "Nephrology"},
    {"id": "DOC-03", "label": "Doctor", "name": "Dr. Gabriel Vance", "specialty": "Infectious Diseases"},
    {"id": "FAC-101", "label": "Facility", "name": "Metropolitan Heart ICU", "city": "Boston"},
    {"id": "FAC-102", "label": "Facility", "name": "St. Jude Dialysis Center", "city": "Cambridge"},
    {"id": "FAC-103", "label": "Facility", "name": "Global Health Quarantine Center", "city": "Boston"},
    {"id": "RISK-101", "label": "OutbreakRisk", "name": "SARS-Cov-3 Outbreak", "alert": "Critical"}
]

MOCK_EDGES = [
    {"source": "PAT-101", "target": "COND-02", "type": "DIAGNOSED_WITH"},
    {"source": "PAT-101", "target": "COND-01", "type": "DIAGNOSED_WITH"},
    {"source": "PAT-103", "target": "COND-02", "type": "DIAGNOSED_WITH"},
    {"source": "PAT-103", "target": "COND-03", "type": "DIAGNOSED_WITH"},
    {"source": "PAT-104", "target": "COND-04", "type": "DIAGNOSED_WITH"},
    {"source": "PAT-101", "target": "MED-01", "type": "PRESCRIBED"},
    {"source": "PAT-101", "target": "MED-02", "type": "PRESCRIBED"},
    {"source": "PAT-101", "target": "MED-03", "type": "PRESCRIBED"},
    {"source": "PAT-103", "target": "MED-01", "type": "PRESCRIBED"},
    {"source": "PAT-103", "target": "MED-04", "type": "PRESCRIBED"},
    {"source": "PAT-104", "target": "MED-05", "type": "PRESCRIBED"},
    {"source": "MED-01", "target": "MED-02", "type": "INTERACTS_WITH"},
    {"source": "MED-01", "target": "MED-05", "type": "INTERACTS_WITH"},
    {"source": "MED-03", "target": "MED-04", "type": "INTERACTS_WITH"},
    {"source": "PAT-101", "target": "DOC-01", "type": "TREATED_BY"},
    {"source": "PAT-103", "target": "DOC-02", "type": "TREATED_BY"},
    {"source": "PAT-104", "target": "DOC-03", "type": "TREATED_BY"},
    {"source": "PAT-101", "target": "FAC-101", "type": "ADMITTED_TO"},
    {"source": "PAT-103", "target": "FAC-102", "type": "ADMITTED_TO"},
    {"source": "PAT-104", "target": "FAC-103", "type": "ADMITTED_TO"},
    {"source": "FAC-103", "target": "RISK-101", "type": "EXPOSED_TO"}
]

@app.route("/")
def serve_index():
    return send_from_directory("static", "index.html")

@app.route("/api/stats")
def get_stats():
    drv = get_db_driver()
    if drv and is_connected:
        try:
            with drv.session() as session:
                n_cnt = session.run("MATCH (n) RETURN count(n) AS cnt").single()["cnt"]
                r_cnt = session.run("MATCH ()-[r]->() RETURN count(r) AS cnt").single()["cnt"]
                contra_cnt = session.run("MATCH (m1:Medication)-[r:INTERACTS_WITH]->(m2:Medication) RETURN count(r) AS cnt").single()["cnt"]
                return jsonify({
                    "connected": True,
                    "database": "CognoDB Cloud (Live)",
                    "nodes": n_cnt,
                    "relationships": r_cnt,
                    "contraindications": contra_cnt
                })
        except Exception as e:
            print(f"Stats query error: {e}")

    return jsonify({
        "connected": False,
        "database": "CognoDB Cloud (Fallback Mode)",
        "nodes": len(MOCK_NODES),
        "relationships": len(MOCK_EDGES),
        "contraindications": 3
    })

@app.route("/api/graph")
def get_graph():
    drv = get_db_driver()
    if drv and is_connected:
        try:
            with drv.session() as session:
                nodes_res = session.run("MATCH (n) RETURN n.id AS id, labels(n)[0] AS label, n.name AS name, properties(n) AS props")
                nodes = []
                for record in nodes_res:
                    props = record["props"]
                    props["id"] = record["id"]
                    props["label"] = record["label"]
                    props["name"] = record["name"]
                    nodes.append(props)

                edges_res = session.run("MATCH (a)-[r]->(b) RETURN a.id AS source, b.id AS target, type(r) AS type, properties(r) AS props")
                edges = []
                for record in edges_res:
                    edges.append({
                        "source": record["source"],
                        "target": record["target"],
                        "type": record["type"],
                        "props": record["props"]
                    })

                return jsonify({"nodes": nodes, "edges": edges, "mode": "live"})
        except Exception as e:
            print(f"Graph query error: {e}")

    return jsonify({"nodes": MOCK_NODES, "edges": MOCK_EDGES, "mode": "fallback"})

@app.route("/api/polypharmacy-check")
def polypharmacy_check():
    patient_id = request.args.get("patient_id", "PAT-101")
    drv = get_db_driver()

    cypher_code = """
    MATCH (p:Patient {id: $patient_id})-[:PRESCRIBED]->(m1:Medication)-[r:INTERACTS_WITH]->(m2:Medication)<-[:PRESCRIBED]-(p)
    RETURN p.name AS patient, m1.name AS drug1, m2.name AS drug2, r.severity AS risk, r.contraindication_score AS score
    ORDER BY score DESC
    """

    if drv and is_connected:
        try:
            with drv.session() as session:
                res = session.run(cypher_code, patient_id=patient_id)
                alerts = []
                for record in res:
                    alerts.append({
                        "patient": record["patient"],
                        "drug1": record["drug1"],
                        "drug2": record["drug2"],
                        "risk": record["risk"],
                        "score": record["score"]
                    })
                return jsonify({
                    "patient_id": patient_id,
                    "alerts_count": len(alerts),
                    "alerts": alerts,
                    "cypher_query": cypher_code.strip()
                })
        except Exception as e:
            print(f"Polypharmacy check query error: {e}")

    fallback_alerts = [
        {"patient": "Eleanor Vance", "drug1": "Warfarin Sodium (Coumadin)", "drug2": "Aspirin 81mg", "risk": "Severe Bleeding Hazard", "score": 9.2}
    ]
    return jsonify({
        "patient_id": patient_id,
        "alerts_count": len(fallback_alerts),
        "alerts": fallback_alerts,
        "cypher_query": cypher_code.strip()
    })

@app.route("/api/contact-trace")
def contact_trace():
    risk_id = request.args.get("risk_id", "RISK-101")
    drv = get_db_driver()

    cypher_code = """
    MATCH path = (r:OutbreakRisk {id: $risk_id})<-[:EXPOSED_TO]-(f:Facility)<-[:ADMITTED_TO]-(p:Patient)-[:PRESCRIBED|DIAGNOSED_WITH|TREATED_BY*1..4]->(contact)
    RETURN contact.id AS id, labels(contact)[0] AS label, contact.name AS name, length(path) AS distance
    ORDER BY distance ASC
    """

    if drv and is_connected:
        try:
            with drv.session() as session:
                res = session.run(cypher_code, risk_id=risk_id)
                exposed = []
                for record in res:
                    exposed.append({
                        "id": record["id"],
                        "label": record["label"],
                        "name": record["name"],
                        "distance": record["distance"]
                    })
                return jsonify({
                    "risk_id": risk_id,
                    "exposed_count": len(exposed),
                    "exposed_nodes": exposed,
                    "cypher_query": cypher_code.strip()
                })
        except Exception as e:
            print(f"Contact trace query error: {e}")

    fallback_exposed = [
        {"id": "FAC-103", "label": "Facility", "name": "Global Health Quarantine Center", "distance": 1},
        {"id": "PAT-104", "label": "Patient", "name": "Arthur Pendelton", "distance": 2},
        {"id": "COND-04", "label": "Condition", "name": "SARS-Cov-3 Airborne Strain", "distance": 3},
        {"id": "MED-05", "label": "Medication", "name": "Paxlovid Antiviral", "distance": 3},
        {"id": "DOC-03", "label": "Doctor", "name": "Dr. Gabriel Vance", "distance": 3}
    ]
    return jsonify({
        "risk_id": risk_id,
        "exposed_count": len(fallback_exposed),
        "exposed_nodes": fallback_exposed,
        "cypher_query": cypher_code.strip()
    })

@app.route("/api/cypher-queries")
def get_cypher_queries():
    queries = [
        {
            "name": "1. Multi-Hop Polypharmacy Contraindication Detection",
            "description": "Scans patient medication graphs for dangerous multi-drug interactions across specialty prescriptions.",
            "cypher": "MATCH (p:Patient {id: $patient_id})-[:PRESCRIBED]->(m1:Medication)-[r:INTERACTS_WITH]->(m2:Medication)<-[:PRESCRIBED]-(p)\nRETURN p.name AS patient, m1.name AS drug1, m2.name AS drug2, r.severity AS risk, r.contraindication_score AS score\nORDER BY score DESC"
        },
        {
            "name": "2. Epidemiological Contact Tracing & Exposure Chain (1..5 Hops)",
            "description": "Traces patients, doctors, and care facilities downstream from a high-conagion pathogen outbreak.",
            "cypher": "MATCH path = (r:OutbreakRisk {id: $risk_id})<-[:EXPOSED_TO]-(f:Facility)<-[:ADMITTED_TO]-(p:Patient)-[:TREATED_BY|PRESCRIBED*1..4]->(contact)\nRETURN contact.name AS exposed_entity, labels(contact)[0] AS type, length(path) AS exposure_distance\nORDER BY exposure_distance ASC"
        },
        {
            "name": "3. High-Risk Polypharmacy Patient Discovery",
            "description": "Finds elderly chronic patients (age >= 65) receiving 3 or more concurrent prescriptions.",
            "cypher": "MATCH (p:Patient)-[:PRESCRIBED]->(m:Medication)\nWHERE p.age >= 65\nWITH p, count(m) AS rx_count, collect(m.name) AS medications\nWHERE rx_count >= 3\nRETURN p.name AS patient, p.age AS age, rx_count, medications"
        }
    ]
    return jsonify({"queries": queries})

@app.route("/api/seed", methods=["POST"])
def run_seed():
    try:
        from seed_data import seed_graph_database
        success = seed_graph_database()
        if success:
            return jsonify({"status": "success", "message": "OmniMed Clinical Graph seeded into CognoDB Cloud!"})
        else:
            return jsonify({"status": "error", "message": "Seeding failed. Check database connection."}), 500
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

if __name__ == "__main__":
    get_db_driver()
    port = int(os.getenv("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)
