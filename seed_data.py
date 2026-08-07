import os
import time
from dotenv import load_dotenv
from neo4j import GraphDatabase

load_dotenv()

COGNODB_URI = os.getenv("COGNODB_URI", "bolt+s://db-3f5c698d.databases.cognodb.com")
COGNODB_USER = os.getenv("COGNODB_USER", "cognodb")
COGNODB_PASSWORD = os.getenv("COGNODB_PASSWORD", "c36ed09de8f3d2a6fbd0c88797d3c721")

# Realistic Supply Chain Graph Seed Data
SEED_PRODUCTS = [
    {"id": "PROD-101", "name": "Apex EV Autonomous Shuttle", "category": "Automotive", "annual_revenue_usd": 45000000},
    {"id": "PROD-102", "name": "PulseMed Portable Ultrasound", "category": "Healthcare", "annual_revenue_usd": 28000000},
    {"id": "PROD-103", "name": "SkyBound Flight Avionics Engine", "category": "Aerospace", "annual_revenue_usd": 62000000}
]

SEED_COMPONENTS = [
    # Tier-1 Sub-assemblies
    {"id": "COMP-01", "name": "LiDAR Sensor Array Subassembly", "category": "Sensors", "criticality": "Critical"},
    {"id": "COMP-02", "name": "High-Voltage Battery Pack Assembly", "category": "Power", "criticality": "Critical"},
    {"id": "COMP-03", "name": "Piezoelectric Acoustic Transducer", "category": "Medical Optics", "criticality": "High"},
    {"id": "COMP-04", "name": "Flight Navigation Processing Module", "category": "Avionics", "criticality": "Critical"},
    
    # Tier-2 Components
    {"id": "COMP-10", "name": "32-Bit Microcontroller IC (MCU)", "category": "Semiconductors", "criticality": "Critical"},
    {"id": "COMP-11", "name": "Solid-State Silicon Wafer (300mm)", "category": "Raw Wafers", "criticality": "Critical"},
    {"id": "COMP-12", "name": "Neodymium Rare-Earth Magnet Block", "category": "Materials", "criticality": "High"},
    {"id": "COMP-13", "name": "Titanium Alloy Structural Casing", "category": "Metals", "criticality": "Medium"},
    
    # Tier-3 Raw Materials
    {"id": "COMP-20", "name": "High-Purity Quartz Crystal Silica", "category": "Chemicals", "criticality": "High"},
    {"id": "COMP-21", "name": "Refined Lithium Hydroxide Powder", "category": "Chemicals", "criticality": "Critical"}
]

SEED_SUPPLIERS = [
    {"id": "SUPP-A", "name": "OptiVision Photonics Ltd", "tier": "Tier 1", "country": "Taiwan", "reliability_score": 94},
    {"id": "SUPP-B", "name": "Voltaic Power Systems Corp", "tier": "Tier 1", "country": "South Korea", "reliability_score": 91},
    {"id": "SUPP-C", "name": "AeroNav Avionics Systems", "tier": "Tier 1", "country": "United States", "reliability_score": 96},
    {"id": "SUPP-D", "name": "MicroSil Silicon Foundry", "tier": "Tier 2", "country": "Taiwan", "reliability_score": 88},
    {"id": "SUPP-E", "name": "Nordic Rare Earths GmbH", "tier": "Tier 2", "country": "Germany", "reliability_score": 85},
    {"id": "SUPP-F", "name": "GlobalSilica Refineries Inc", "tier": "Tier 3", "country": "Japan", "reliability_score": 79}
]

SEED_FACILITIES = [
    {"id": "FAC-1", "name": "Hsinchu Science Park Fab 4", "facility_type": "Semiconductor Fab", "city": "Hsinchu", "country": "Taiwan"},
    {"id": "FAC-2", "name": "Ulsan Battery Gigafactory", "facility_type": "Battery Plant", "city": "Ulsan", "country": "South Korea"},
    {"id": "FAC-3", "name": "Dresden Materials Refinery", "facility_type": "Chemical Processing", "city": "Dresden", "country": "Germany"},
    {"id": "FAC-4", "name": "Kyushu Quartz Smelter", "facility_type": "Smelter", "city": "Fukuoka", "country": "Japan"}
]

SEED_RISKS = [
    {"id": "RISK-01", "risk_type": "Geopolitical Strait Tension", "severity": "High", "probability": 0.35},
    {"id": "RISK-02", "risk_type": "Typhoon & Flooding Threat", "severity": "Medium", "probability": 0.40},
    {"id": "RISK-03", "risk_type": "Lithium Export Ban Policy", "severity": "Critical", "probability": 0.25}
]

# Relationships
SEED_RELATIONSHIPS = [
    # Product -> Component (REQUIRES)
    ("PROD-101", "REQUIRES", "COMP-01", {"quantity": 4, "assembly_stage": "Final Assembly"}),
    ("PROD-101", "REQUIRES", "COMP-02", {"quantity": 1, "assembly_stage": "Chassis"}),
    ("PROD-102", "REQUIRES", "COMP-03", {"quantity": 2, "assembly_stage": "Probe Head"}),
    ("PROD-103", "REQUIRES", "COMP-04", {"quantity": 2, "assembly_stage": "Cockpit Controls"}),

    # Component -> Sub-Component (COMPOSED_OF)
    ("COMP-01", "COMPOSED_OF", "COMP-10", {"sub_quantity": 2, "lead_time_days": 45}),
    ("COMP-02", "COMPOSED_OF", "COMP-12", {"sub_quantity": 16, "lead_time_days": 60}),
    ("COMP-04", "COMPOSED_OF", "COMP-10", {"sub_quantity": 4, "lead_time_days": 45}),
    ("COMP-10", "COMPOSED_OF", "COMP-11", {"sub_quantity": 1, "lead_time_days": 90}),
    ("COMP-11", "COMPOSED_OF", "COMP-20", {"sub_quantity": 1, "lead_time_days": 120}),
    ("COMP-12", "COMPOSED_OF", "COMP-21", {"sub_quantity": 1, "lead_time_days": 75}),

    # Supplier -> Component (SUPPLIES)
    ("SUPP-A", "SUPPLIES", "COMP-01", {"single_source": True, "share_percentage": 100}),
    ("SUPP-B", "SUPPLIES", "COMP-02", {"single_source": True, "share_percentage": 100}),
    ("SUPP-C", "SUPPLIES", "COMP-04", {"single_source": False, "share_percentage": 70}),
    ("SUPP-D", "SUPPLIES", "COMP-10", {"single_source": True, "share_percentage": 100}),
    ("SUPP-D", "SUPPLIES", "COMP-11", {"single_source": True, "share_percentage": 100}),
    ("SUPP-E", "SUPPLIES", "COMP-12", {"single_source": False, "share_percentage": 85}),
    ("SUPP-F", "SUPPLIES", "COMP-20", {"single_source": True, "share_percentage": 100}),

    # Supplier -> Facility (OPERATES)
    ("SUPP-D", "OPERATES", "FAC-1", {"primary_site": True}),
    ("SUPP-B", "OPERATES", "FAC-2", {"primary_site": True}),
    ("SUPP-E", "OPERATES", "FAC-3", {"primary_site": True}),
    ("SUPP-F", "OPERATES", "FAC-4", {"primary_site": True}),

    # Facility -> DisruptionRisk (EXPOSED_TO)
    ("FAC-1", "EXPOSED_TO", "RISK-01", {"impact_delay_weeks": 8}),
    ("FAC-1", "EXPOSED_TO", "RISK-02", {"impact_delay_weeks": 3}),
    ("FAC-4", "EXPOSED_TO", "RISK-02", {"impact_delay_weeks": 4})
]

def seed_graph_database(uri=COGNODB_URI, user=COGNODB_USER, password=COGNODB_PASSWORD):
    print("============================================================")
    print("       NEXUSTRACE GRAPH DATABASE SEEDING SCRIPT             ")
    print("============================================================")
    print(f"Connecting to: {uri} (User: {user})")

    try:
        driver = GraphDatabase.driver(uri, auth=(user, password))
        driver.verify_connectivity()
        print("Connected to CognoDB Cloud successfully!")
    except Exception as e:
        print(f"Connection failed: {e}")
        return False

    with driver.session() as session:
        # 1. Clean existing database
        print("\nClearing existing nodes and relationships...")
        session.run("MATCH (n) DETACH DELETE n")

        # 2. Create constraints & indexes
        print("Creating constraints and indexes...")
        session.run("CREATE CONSTRAINT prod_id IF NOT EXISTS FOR (p:Product) REQUIRE p.id IS UNIQUE")
        session.run("CREATE CONSTRAINT comp_id IF NOT EXISTS FOR (c:Component) REQUIRE c.id IS UNIQUE")
        session.run("CREATE CONSTRAINT supp_id IF NOT EXISTS FOR (s:Supplier) REQUIRE s.id IS UNIQUE")

        # 3. Insert Product Nodes
        print(f"Inserting {len(SEED_PRODUCTS)} Product nodes...")
        for p in SEED_PRODUCTS:
            session.run(
                "CREATE (p:Product {id: $id, name: $name, category: $category, annual_revenue_usd: $annual_revenue_usd})",
                p
            )

        # 4. Insert Component Nodes
        print(f"Inserting {len(SEED_COMPONENTS)} Component nodes...")
        for c in SEED_COMPONENTS:
            session.run(
                "CREATE (c:Component {id: $id, name: $name, category: $category, criticality: $criticality})",
                c
            )

        # 5. Insert Supplier Nodes
        print(f"Inserting {len(SEED_SUPPLIERS)} Supplier nodes...")
        for s in SEED_SUPPLIERS:
            session.run(
                "CREATE (s:Supplier {id: $id, name: $name, tier: $tier, country: $country, reliability_score: $reliability_score})",
                s
            )

        # 6. Insert Facility Nodes
        print(f"Inserting {len(SEED_FACILITIES)} Facility nodes...")
        for f in SEED_FACILITIES:
            session.run(
                "CREATE (f:Facility {id: $id, name: $name, facility_type: $facility_type, city: $city, country: $country})",
                f
            )

        # 7. Insert DisruptionRisk Nodes
        print(f"Inserting {len(SEED_RISKS)} DisruptionRisk nodes...")
        for r in SEED_RISKS:
            session.run(
                "CREATE (r:DisruptionRisk {id: $id, risk_type: $risk_type, severity: $severity, probability: $probability})",
                r
            )

        # 8. Insert Typed Relationships
        print(f"Creating {len(SEED_RELATIONSHIPS)} typed relationships...")
        for src_id, rel_type, dst_id, props in SEED_RELATIONSHIPS:
            query = f"""
            MATCH (a), (b)
            WHERE a.id = $src_id AND b.id = $dst_id
            CREATE (a)-[r:{rel_type}]->(b)
            SET r += $props
            """
            session.run(query, src_id=src_id, dst_id=dst_id, props=props)

        # 9. Verify database counts
        res_nodes = session.run("MATCH (n) RETURN count(n) AS cnt").single()["cnt"]
        res_rels = session.run("MATCH ()-[r]->() RETURN count(r) AS cnt").single()["cnt"]
        
        print("\n============================================================")
        print(f"SUCCESS: Seeded NexusTrace Supply Chain Graph!")
        print(f"         Total Nodes in DB: {res_nodes}")
        print(f"         Total Relationships in DB: {res_rels}")
        print("============================================================")

    driver.close()
    return True

if __name__ == "__main__":
    seed_graph_database()
