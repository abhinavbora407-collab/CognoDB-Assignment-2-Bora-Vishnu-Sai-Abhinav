import os
import time
from dotenv import load_dotenv
from neo4j import GraphDatabase

load_dotenv()

COGNODB_URI = os.getenv("COGNODB_URI", "bolt+s://db-3f5c698d.databases.cognodb.com")
COGNODB_USER = os.getenv("COGNODB_USER", "cognodb")
COGNODB_PASSWORD = os.getenv("COGNODB_PASSWORD", "c36ed09de8f3d2a6fbd0c88797d3c721")

# Realistic Healthcare & Clinical Graph Seed Data
SEED_PATIENTS = [
    {"id": "PAT-101", "name": "Eleanor Vance", "age": 68, "blood_type": "A+", "risk_level": "High"},
    {"id": "PAT-102", "name": "Marcus Chen", "age": 45, "blood_type": "O-", "risk_level": "Medium"},
    {"id": "PAT-103", "name": "Sophia Rodriguez", "age": 72, "blood_type": "B+", "risk_level": "Critical"},
    {"id": "PAT-104", "name": "Arthur Pendelton", "age": 59, "blood_type": "AB+", "risk_level": "High"},
    {"id": "PAT-105", "name": "Chloe Bennett", "age": 29, "blood_type": "O+", "risk_level": "Low"}
]

SEED_CONDITIONS = [
    {"id": "COND-01", "name": "Type 2 Diabetes Mellitus", "icd10_code": "E11.9", "severity": "Chronic"},
    {"id": "COND-02", "name": "Atrial Fibrillation", "icd10_code": "I48.91", "severity": "High"},
    {"id": "COND-03", "name": "Chronic Kidney Disease Stage 3", "icd10_code": "N18.3", "severity": "Critical"},
    {"id": "COND-04", "name": "Severe Acute Respiratory Syndrome (SARS-Cov-3)", "icd10_code": "U07.1", "severity": "Critical"}
]

SEED_MEDICATIONS = [
    {"id": "MED-01", "name": "Warfarin Sodium (Coumadin)", "class": "Anticoagulant", "black_box_warning": True},
    {"id": "MED-02", "name": "Aspirin 81mg (Acetylsalicylic Acid)", "class": "NSAID / Antiplatelet", "black_box_warning": False},
    {"id": "MED-03", "name": "Metformin Hydrochloride", "class": "Antidiabetic", "black_box_warning": True},
    {"id": "MED-04", "name": "Lisinopril ACE Inhibitor", "class": "Antihypertensive", "black_box_warning": True},
    {"id": "MED-05", "name": "Paxlovid Antiviral", "class": "Protease Inhibitor", "black_box_warning": True}
]

SEED_DOCTORS = [
    {"id": "DOC-01", "name": "Dr. Aris Thorne", "specialty": "Cardiology", "hospital_affiliation": "Metropolitan Heart Institute"},
    {"id": "DOC-02", "name": "Dr. Maya Lin", "specialty": "Nephrology", "hospital_affiliation": "St. Jude Medical Center"},
    {"id": "DOC-03", "name": "Dr. Gabriel Vance", "specialty": "Infectious Diseases", "hospital_affiliation": "Global Health Research Hospital"}
]

SEED_FACILITIES = [
    {"id": "FAC-101", "name": "Metropolitan Heart Institute ICU", "facility_type": "Specialty Hospital", "city": "Boston", "containment_level": "Level 2"},
    {"id": "FAC-102", "name": "St. Jude Outpatient Dialysis Center", "facility_type": "Clinic", "city": "Cambridge", "containment_level": "Level 1"},
    {"id": "FAC-103", "name": "Global Health Quarantine Facility", "facility_type": "Regional Quarantine Center", "city": "Boston", "containment_level": "Level 4"}
]

SEED_OUTBREAKS = [
    {"id": "RISK-101", "pathogen_type": "SARS-Cov-3 Airborne Strain", "contagion_rate": 3.8, "alert_level": "Critical"},
    {"id": "RISK-102", "pathogen_type": "Multi-Drug Resistant Candida Auris", "contagion_rate": 2.1, "alert_level": "High"}
]

SEED_RELATIONSHIPS = [
    # Patient -> Condition (DIAGNOSED_WITH)
    ("PAT-101", "DIAGNOSED_WITH", "COND-02", {"diagnosed_year": 2021, "status": "Active"}),
    ("PAT-101", "DIAGNOSED_WITH", "COND-01", {"diagnosed_year": 2018, "status": "Managed"}),
    ("PAT-103", "DIAGNOSED_WITH", "COND-02", {"diagnosed_year": 2019, "status": "Active"}),
    ("PAT-103", "DIAGNOSED_WITH", "COND-03", {"diagnosed_year": 2023, "status": "Critical"}),
    ("PAT-104", "DIAGNOSED_WITH", "COND-04", {"diagnosed_year": 2026, "status": "Acute Isolation"}),

    # Patient -> Medication (PRESCRIBED)
    ("PAT-101", "PRESCRIBED", "MED-01", {"dosage": "5mg Daily", "prescribed_by": "DOC-01"}),
    ("PAT-101", "PRESCRIBED", "MED-02", {"dosage": "81mg Daily", "prescribed_by": "DOC-01"}),
    ("PAT-101", "PRESCRIBED", "MED-03", {"dosage": "500mg Twice Daily", "prescribed_by": "DOC-02"}),
    ("PAT-103", "PRESCRIBED", "MED-01", {"dosage": "2.5mg Daily", "prescribed_by": "DOC-01"}),
    ("PAT-103", "PRESCRIBED", "MED-04", {"dosage": "10mg Daily", "prescribed_by": "DOC-02"}),
    ("PAT-104", "PRESCRIBED", "MED-05", {"dosage": "300mg Twice Daily", "prescribed_by": "DOC-03"}),

    # Medication -> Medication (INTERACTS_WITH - Adverse Polypharmacy Contraindication)
    ("MED-01", "INTERACTS_WITH", "MED-02", {"severity": "Severe Bleeding Hazard", "contraindication_score": 9.2}),
    ("MED-01", "INTERACTS_WITH", "MED-05", {"severity": "Major Toxicity Surge", "contraindication_score": 9.8}),
    ("MED-03", "INTERACTS_WITH", "MED-04", {"severity": "Lactic Acidosis Risk", "contraindication_score": 7.5}),

    # Patient -> Doctor (TREATED_BY)
    ("PAT-101", "TREATED_BY", "DOC-01", {"primary_care": True}),
    ("PAT-101", "TREATED_BY", "DOC-02", {"primary_care": False}),
    ("PAT-103", "TREATED_BY", "DOC-02", {"primary_care": True}),
    ("PAT-104", "TREATED_BY", "DOC-03", {"primary_care": True}),

    # Patient -> Facility (ADMITTED_TO)
    ("PAT-101", "ADMITTED_TO", "FAC-101", {"admission_date": "2026-08-01", "bed_id": "ICU-04"}),
    ("PAT-103", "ADMITTED_TO", "FAC-102", {"admission_date": "2026-08-03", "bed_id": "DIA-12"}),
    ("PAT-104", "ADMITTED_TO", "FAC-103", {"admission_date": "2026-08-05", "bed_id": "ISO-01"}),

    # Facility -> OutbreakRisk (EXPOSED_TO)
    ("FAC-103", "EXPOSED_TO", "RISK-101", {"exposure_date": "2026-08-04", "quarantine_status": "Enforced"}),
    ("FAC-101", "EXPOSED_TO", "RISK-102", {"exposure_date": "2026-08-02", "quarantine_status": "Monitored"})
]

def seed_graph_database(uri=COGNODB_URI, user=COGNODB_USER, password=COGNODB_PASSWORD):
    print("============================================================")
    print("       OMNIMED CLINICAL GRAPH DATABASE SEEDING SCRIPT       ")
    print("============================================================")
    print(f"Connecting to CognoDB Cloud: {uri} (User: {user})")

    try:
        driver = GraphDatabase.driver(uri, auth=(user, password))
        driver.verify_connectivity()
        print("Connected to CognoDB Cloud successfully!")
    except Exception as e:
        print(f"Connection failed: {e}")
        return False

    with driver.session() as session:
        # 1. Clear database
        print("\nClearing existing clinical graph data...")
        session.run("MATCH (n) DETACH DELETE n")

        # 2. Create Constraints
        print("Creating constraints and indexes...")
        session.run("CREATE CONSTRAINT pat_id IF NOT EXISTS FOR (p:Patient) REQUIRE p.id IS UNIQUE")
        session.run("CREATE CONSTRAINT med_id IF NOT EXISTS FOR (m:Medication) REQUIRE m.id IS UNIQUE")
        session.run("CREATE CONSTRAINT doc_id IF NOT EXISTS FOR (d:Doctor) REQUIRE d.id IS UNIQUE")

        # 3. Insert Patient Nodes
        print(f"Inserting {len(SEED_PATIENTS)} Patient nodes...")
        for p in SEED_PATIENTS:
            session.run("CREATE (p:Patient {id: $id, name: $name, age: $age, blood_type: $blood_type, risk_level: $risk_level})", p)

        # 4. Insert Condition Nodes
        print(f"Inserting {len(SEED_CONDITIONS)} Condition nodes...")
        for c in SEED_CONDITIONS:
            session.run("CREATE (c:Condition {id: $id, name: $name, icd10_code: $icd10_code, severity: $severity})", c)

        # 5. Insert Medication Nodes
        print(f"Inserting {len(SEED_MEDICATIONS)} Medication nodes...")
        for m in SEED_MEDICATIONS:
            session.run("CREATE (m:Medication {id: $id, name: $name, class: $class, black_box_warning: $black_box_warning})", m)

        # 6. Insert Doctor Nodes
        print(f"Inserting {len(SEED_DOCTORS)} Doctor nodes...")
        for d in SEED_DOCTORS:
            session.run("CREATE (d:Doctor {id: $id, name: $name, specialty: $specialty, hospital_affiliation: $hospital_affiliation})", d)

        # 7. Insert Facility Nodes
        print(f"Inserting {len(SEED_FACILITIES)} Facility nodes...")
        for f in SEED_FACILITIES:
            session.run("CREATE (f:Facility {id: $id, name: $name, facility_type: $facility_type, city: $city, containment_level: $containment_level})", f)

        # 8. Insert OutbreakRisk Nodes
        print(f"Inserting {len(SEED_OUTBREAKS)} OutbreakRisk nodes...")
        for o in SEED_OUTBREAKS:
            session.run("CREATE (o:OutbreakRisk {id: $id, pathogen_type: $pathogen_type, contagion_rate: $contagion_rate, alert_level: $alert_level})", o)

        # 9. Insert Typed Relationships
        print(f"Creating {len(SEED_RELATIONSHIPS)} clinical relationships...")
        for src_id, rel_type, dst_id, props in SEED_RELATIONSHIPS:
            query = f"""
            MATCH (a), (b)
            WHERE a.id = $src_id AND b.id = $dst_id
            CREATE (a)-[r:{rel_type}]->(b)
            SET r += $props
            """
            session.run(query, src_id=src_id, dst_id=dst_id, props=props)

        # Verify
        res_nodes = session.run("MATCH (n) RETURN count(n) AS cnt").single()["cnt"]
        res_rels = session.run("MATCH ()-[r]->() RETURN count(r) AS cnt").single()["cnt"]

        print("\n============================================================")
        print("SUCCESS: Seeded OmniMed Clinical Graph into CognoDB Cloud!")
        print(f"         Total Patient & Clinical Nodes: {res_nodes}")
        print(f"         Total Clinical Relationships: {res_rels}")
        print("============================================================")

    driver.close()
    return True

if __name__ == "__main__":
    seed_graph_database()
