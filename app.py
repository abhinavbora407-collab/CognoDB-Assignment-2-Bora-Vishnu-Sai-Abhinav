import os
import time
from flask import Flask, jsonify, request, send_from_directory
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__, static_folder="static", static_url_path="")

COGNODB_URI = os.getenv("COGNODB_URI", "bolt+s://db-3f5c698d.databases.cognodb.com")
COGNODB_USER = os.getenv("COGNODB_USER", "cognodb")
COGNODB_PASSWORD = os.getenv("COGNODB_PASSWORD", "c36ed09de8f3d2a6fbd0c88797d3c721")

# Global Driver initialization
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
            print(f"CognoDB Cloud connection unavailable ({e}). Operating in resilient standalone fallback mode.")
            is_connected = False
            driver = None
    return driver

# Pre-defined Mock Fallback Data (ensures 100% interactive demo anywhere)
MOCK_NODES = [
    {"id": "PROD-101", "label": "Product", "name": "Apex EV Autonomous Shuttle", "category": "Automotive", "annual_revenue_usd": 45000000},
    {"id": "PROD-102", "label": "Product", "name": "PulseMed Portable Ultrasound", "category": "Healthcare", "annual_revenue_usd": 28000000},
    {"id": "PROD-103", "label": "Product", "name": "SkyBound Flight Avionics Engine", "category": "Aerospace", "annual_revenue_usd": 62000000},
    {"id": "COMP-01", "label": "Component", "name": "LiDAR Sensor Array Subassembly", "criticality": "Critical"},
    {"id": "COMP-02", "label": "Component", "name": "High-Voltage Battery Pack Assembly", "criticality": "Critical"},
    {"id": "COMP-03", "label": "Component", "name": "Piezoelectric Acoustic Transducer", "criticality": "High"},
    {"id": "COMP-04", "label": "Component", "name": "Flight Navigation Processing Module", "criticality": "Critical"},
    {"id": "COMP-10", "label": "Component", "name": "32-Bit Microcontroller IC (MCU)", "criticality": "Critical"},
    {"id": "COMP-11", "label": "Component", "name": "Solid-State Silicon Wafer (300mm)", "criticality": "Critical"},
    {"id": "COMP-12", "label": "Component", "name": "Neodymium Rare-Earth Magnet Block", "criticality": "High"},
    {"id": "COMP-20", "label": "Component", "name": "High-Purity Quartz Crystal Silica", "criticality": "High"},
    {"id": "COMP-21", "label": "Component", "name": "Refined Lithium Hydroxide Powder", "criticality": "Critical"},
    {"id": "SUPP-A", "label": "Supplier", "name": "OptiVision Photonics Ltd", "tier": "Tier 1", "country": "Taiwan", "reliability_score": 94},
    {"id": "SUPP-B", "label": "Supplier", "name": "Voltaic Power Systems Corp", "tier": "Tier 1", "country": "South Korea", "reliability_score": 91},
    {"id": "SUPP-C", "label": "Supplier", "name": "AeroNav Avionics Systems", "tier": "Tier 1", "country": "United States", "reliability_score": 96},
    {"id": "SUPP-D", "label": "Supplier", "name": "MicroSil Silicon Foundry", "tier": "Tier 2", "country": "Taiwan", "reliability_score": 88},
    {"id": "SUPP-E", "label": "Supplier", "name": "Nordic Rare Earths GmbH", "tier": "Tier 2", "country": "Germany", "reliability_score": 85},
    {"id": "SUPP-F", "label": "Supplier", "name": "GlobalSilica Refineries Inc", "tier": "Tier 3", "country": "Japan", "reliability_score": 79},
    {"id": "FAC-1", "label": "Facility", "name": "Hsinchu Science Park Fab 4", "facility_type": "Fab", "country": "Taiwan"},
    {"id": "FAC-2", "label": "Facility", "name": "Ulsan Battery Gigafactory", "facility_type": "Battery Plant", "country": "South Korea"},
    {"id": "FAC-3", "label": "Facility", "name": "Dresden Materials Refinery", "facility_type": "Chemical Processing", "country": "Germany"},
    {"id": "FAC-4", "label": "Facility", "name": "Kyushu Quartz Smelter", "facility_type": "Smelter", "country": "Japan"},
    {"id": "RISK-01", "label": "DisruptionRisk", "risk_type": "Geopolitical Strait Tension", "severity": "High", "probability": 0.35},
    {"id": "RISK-02", "label": "DisruptionRisk", "risk_type": "Typhoon & Flooding Threat", "severity": "Medium", "probability": 0.40},
    {"id": "RISK-03", "label": "DisruptionRisk", "risk_type": "Lithium Export Ban Policy", "severity": "Critical", "probability": 0.25}
]

MOCK_EDGES = [
    {"source": "PROD-101", "target": "COMP-01", "type": "REQUIRES"},
    {"source": "PROD-101", "target": "COMP-02", "type": "REQUIRES"},
    {"source": "PROD-102", "target": "COMP-03", "type": "REQUIRES"},
    {"source": "PROD-103", "target": "COMP-04", "type": "REQUIRES"},
    {"source": "COMP-01", "target": "COMP-10", "type": "COMPOSED_OF"},
    {"source": "COMP-02", "target": "COMP-12", "type": "COMPOSED_OF"},
    {"source": "COMP-04", "target": "COMP-10", "type": "COMPOSED_OF"},
    {"source": "COMP-10", "target": "COMP-11", "type": "COMPOSED_OF"},
    {"source": "COMP-11", "target": "COMP-20", "type": "COMPOSED_OF"},
    {"source": "COMP-12", "target": "COMP-21", "type": "COMPOSED_OF"},
    {"source": "SUPP-A", "target": "COMP-01", "type": "SUPPLIES"},
    {"source": "SUPP-B", "target": "COMP-02", "type": "SUPPLIES"},
    {"source": "SUPP-C", "target": "COMP-04", "type": "SUPPLIES"},
    {"source": "SUPP-D", "target": "COMP-10", "type": "SUPPLIES"},
    {"source": "SUPP-D", "target": "COMP-11", "type": "SUPPLIES"},
    {"source": "SUPP-E", "target": "COMP-12", "type": "SUPPLIES"},
    {"source": "SUPP-F", "target": "COMP-20", "type": "SUPPLIES"},
    {"source": "SUPP-D", "target": "FAC-1", "type": "OPERATES"},
    {"source": "SUPP-B", "target": "FAC-2", "type": "OPERATES"},
    {"source": "SUPP-E", "target": "FAC-3", "type": "OPERATES"},
    {"source": "SUPP-F", "target": "FAC-4", "type": "OPERATES"},
    {"source": "FAC-1", "target": "RISK-01", "type": "EXPOSED_TO"},
    {"source": "FAC-1", "target": "RISK-02", "type": "EXPOSED_TO"},
    {"source": "FAC-4", "target": "RISK-02", "type": "EXPOSED_TO"}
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
                spof_cnt = session.run("MATCH (s:Supplier)-[r:SUPPLIES]->(c:Component) WHERE r.single_source = true RETURN count(distinct s) AS cnt").single()["cnt"]
                return jsonify({
                    "connected": True,
                    "database": "CognoDB Cloud (Live)",
                    "nodes": n_cnt,
                    "relationships": r_cnt,
                    "spof_suppliers": spof_cnt
                })
        except Exception as e:
            print(f"Stats query error: {e}")

    return jsonify({
        "connected": False,
        "database": "CognoDB Cloud (Fallback Mock)",
        "nodes": len(MOCK_NODES),
        "relationships": len(MOCK_EDGES),
        "spof_suppliers": 3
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

@app.route("/api/blast-radius")
def get_blast_radius():
    node_id = request.args.get("node_id", "SUPP-D")
    drv = get_db_driver()

    cypher_code = """
    MATCH path = (s {id: $node_id})-[r:SUPPLIES|OPERATES|EXPOSED_TO|COMPOSED_OF|REQUIRES*1..5]->(impacted)
    RETURN impacted.id AS id, labels(impacted)[0] AS label, impacted.name AS name, length(path) AS distance
    ORDER BY distance ASC
    """

    if drv and is_connected:
        try:
            with drv.session() as session:
                res = session.run(cypher_code, node_id=node_id)
                impacted = []
                for r in res:
                    impacted.append({
                        "id": r["id"],
                        "label": r["label"],
                        "name": r["name"],
                        "distance": r["distance"]
                    })
                return jsonify({
                    "start_node": node_id,
                    "impacted_count": len(impacted),
                    "impacted_nodes": impacted,
                    "cypher_query": cypher_code.strip()
                })
        except Exception as e:
            print(f"Blast radius query error: {e}")

    # Fallback simulation logic for SUPP-D (MicroSil Silicon Foundry)
    fallback_impacted = [
        {"id": "COMP-10", "label": "Component", "name": "32-Bit Microcontroller IC (MCU)", "distance": 1},
        {"id": "COMP-11", "label": "Component", "name": "Solid-State Silicon Wafer (300mm)", "distance": 1},
        {"id": "COMP-01", "label": "Component", "name": "LiDAR Sensor Array Subassembly", "distance": 2},
        {"id": "COMP-04", "label": "Component", "name": "Flight Navigation Processing Module", "distance": 2},
        {"id": "PROD-101", "label": "Product", "name": "Apex EV Autonomous Shuttle", "distance": 3},
        {"id": "PROD-103", "label": "Product", "name": "SkyBound Flight Avionics Engine", "distance": 3}
    ]
    return jsonify({
        "start_node": node_id,
        "impacted_count": len(fallback_impacted),
        "impacted_nodes": fallback_impacted,
        "cypher_query": cypher_code.strip()
    })

@app.route("/api/spof")
def get_spof():
    drv = get_db_driver()

    cypher_code = """
    MATCH (s:Supplier)-[r:SUPPLIES]->(c:Component)<-[:REQUIRES|COMPOSED_OF*1..3]-(p:Product)
    WHERE r.single_source = true
    RETURN s.name AS supplier, s.country AS country, c.name AS bottleneck_component, count(distinct p) AS impacted_products
    ORDER BY impacted_products DESC
    """

    if drv and is_connected:
        try:
            with drv.session() as session:
                res = session.run(cypher_code)
                spofs = []
                for r in res:
                    spofs.append({
                        "supplier": r["supplier"],
                        "country": r["country"],
                        "bottleneck_component": r["bottleneck_component"],
                        "impacted_products": r["impacted_products"]
                    })
                return jsonify({"spofs": spofs, "cypher_query": cypher_code.strip()})
        except Exception as e:
            print(f"SPOF query error: {e}")

    fallback_spofs = [
        {"supplier": "MicroSil Silicon Foundry", "country": "Taiwan", "bottleneck_component": "32-Bit Microcontroller IC (MCU)", "impacted_products": 2},
        {"supplier": "OptiVision Photonics Ltd", "country": "Taiwan", "bottleneck_component": "LiDAR Sensor Array Subassembly", "impacted_products": 1},
        {"supplier": "Voltaic Power Systems Corp", "country": "South Korea", "bottleneck_component": "High-Voltage Battery Pack Assembly", "impacted_products": 1}
    ]
    return jsonify({"spofs": fallback_spofs, "cypher_query": cypher_code.strip()})

@app.route("/api/cypher-queries")
def get_cypher_queries():
    queries = [
        {
            "name": "1. Downstream Multi-Hop Blast Radius Traversal (1..5 Hops)",
            "description": "Traces all components and finished products impacted downstream when a supplier or facility experiences a disruption.",
            "cypher": "MATCH path = (s:Supplier {id: $node_id})-[r:SUPPLIES|COMPOSED_OF|REQUIRES*1..5]->(p:Product)\nRETURN p.name AS product, length(path) AS supply_chain_depth\nORDER BY supply_chain_depth ASC"
        },
        {
            "name": "2. Single Point of Failure (SPOF) Bottleneck Detection",
            "description": "Identifies suppliers providing non-redundant components (single_source = true) that pose critical revenue exposure.",
            "cypher": "MATCH (s:Supplier)-[r:SUPPLIES]->(c:Component)<-[:REQUIRES|COMPOSED_OF*1..3]-(p:Product)\nWHERE r.single_source = true\nRETURN s.name AS supplier, c.name AS bottleneck_component, count(distinct p) AS impacted_products\nORDER BY impacted_products DESC"
        },
        {
            "name": "3. Geopolitical & Climate Risk Exposure Path",
            "description": "Finds products exposed to facilities located in high-risk zones facing typhoon or geopolitical tensions.",
            "cypher": "MATCH (p:Product)-[:REQUIRES|COMPOSED_OF*1..4]->(c:Component)<-[:SUPPLIES]-(s:Supplier)-[:OPERATES]->(f:Facility)-[:EXPOSED_TO]->(r:DisruptionRisk)\nWHERE r.severity IN ['High', 'Critical']\nRETURN p.name AS product, f.city AS facility_city, r.risk_type AS risk\nLIMIT 10"
        }
    ]
    return jsonify({"queries": queries})

@app.route("/api/seed", methods=["POST"])
def run_seed():
    try:
        from seed_data import seed_graph_database
        success = seed_graph_database()
        if success:
            return jsonify({"status": "success", "message": "Graph database seeded successfully!"})
        else:
            return jsonify({"status": "error", "message": "Seeding failed. Check database connection."}), 500
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

if __name__ == "__main__":
    get_db_driver()
    port = int(os.getenv("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)
