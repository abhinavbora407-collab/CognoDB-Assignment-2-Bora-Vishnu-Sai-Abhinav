document.addEventListener("DOMContentLoaded", () => {
    initTabs();
    fetchStats();
    loadGraph();
    loadCypherQueries();

    document.getElementById("seed-btn").addEventListener("click", handleSeed);
    document.getElementById("run-poly-btn").addEventListener("click", runPolypharmacyCheck);
    document.getElementById("run-trace-btn").addEventListener("click", runContactTrace);
});

// Tab Switching Logic
function initTabs() {
    const tabBtns = document.querySelectorAll(".tab-btn");
    tabBtns.forEach(btn => {
        btn.addEventListener("click", () => {
            tabBtns.forEach(b => b.classList.remove("active"));
            document.querySelectorAll(".tab-content").forEach(c => c.classList.remove("active"));
            
            btn.classList.add("active");
            const targetId = btn.getAttribute("data-tab");
            document.getElementById(targetId).classList.add("active");
        });
    });
}

// Fetch Clinical Stats
async function fetchStats() {
    try {
        const res = await fetch("/api/stats");
        const data = await res.json();
        
        document.getElementById("stat-nodes").textContent = data.nodes;
        document.getElementById("stat-rels").textContent = data.relationships;
        document.getElementById("stat-contra").textContent = data.contraindications;
        document.getElementById("stat-layer").textContent = data.database;
        
        const pill = document.getElementById("db-status-pill");
        const statusText = document.getElementById("db-status-text");
        
        if (data.connected) {
            pill.className = "status-pill online";
            statusText.textContent = "CognoDB Cloud (Connected)";
        } else {
            pill.className = "status-pill offline";
            statusText.textContent = "CognoDB Cloud (Fallback Mode)";
        }
    } catch (e) {
        console.error("Error fetching stats:", e);
    }
}

// Interactive Clinical Graph Canvas Engine
let graphData = { nodes: [], edges: [] };
let selectedNode = null;

async function loadGraph() {
    try {
        const res = await fetch("/api/graph");
        graphData = await res.json();
        renderCanvasGraph(graphData);
    } catch (e) {
        console.error("Error loading graph:", e);
    }
}

function renderCanvasGraph(data) {
    const container = document.getElementById("graph-canvas");
    container.innerHTML = "";
    
    const width = container.clientWidth || 800;
    const height = container.clientHeight || 520;

    const canvas = document.createElement("canvas");
    canvas.width = width;
    canvas.height = height;
    container.appendChild(canvas);

    const ctx = canvas.getContext("2d");

    // Colors mapping
    const colorMap = {
        "Patient": "#a855f7",
        "Condition": "#3b82f6",
        "Medication": "#ef4444",
        "Doctor": "#10b981",
        "Facility": "#f59e0b",
        "OutbreakRisk": "#06b6d4"
    };

    // Radial layout calculation
    const nodes = data.nodes.map((n, idx) => {
        const angle = (idx / data.nodes.length) * 2 * Math.PI;
        const radius = 160 + (idx % 3) * 55;
        return {
            ...n,
            x: width / 2 + radius * Math.cos(angle),
            y: height / 2 + radius * Math.sin(angle)
        };
    });

    const nodeMap = {};
    nodes.forEach(n => nodeMap[n.id] = n);

    const edges = data.edges.filter(e => nodeMap[e.source] && nodeMap[e.target]).map(e => ({
        source: nodeMap[e.source],
        target: nodeMap[e.target],
        type: e.type
    }));

    function draw() {
        ctx.clearRect(0, 0, width, height);

        // Draw Relationships
        ctx.lineWidth = 1;
        ctx.strokeStyle = "rgba(255, 255, 255, 0.15)";
        edges.forEach(e => {
            ctx.beginPath();
            ctx.moveTo(e.source.x, e.source.y);
            ctx.lineTo(e.target.x, e.target.y);
            ctx.stroke();
        });

        // Draw Clinical Nodes
        nodes.forEach(n => {
            ctx.beginPath();
            ctx.arc(n.x, n.y, 14, 0, 2 * Math.PI);
            ctx.fillStyle = colorMap[n.label] || "#94a3b8";
            ctx.fill();
            
            if (selectedNode && selectedNode.id === n.id) {
                ctx.lineWidth = 3;
                ctx.strokeStyle = "#ffffff";
                ctx.stroke();
            }

            ctx.fillStyle = "#e2e8f0";
            ctx.font = "11px Inter";
            ctx.textAlign = "center";
            ctx.fillText(n.name.length > 18 ? n.name.substring(0, 16) + "..." : n.name, n.x, n.y + 26);
        });
    }

    draw();

    // Node inspection click event
    canvas.addEventListener("click", (evt) => {
        const rect = canvas.getBoundingClientRect();
        const mouseX = evt.clientX - rect.left;
        const mouseY = evt.clientY - rect.top;

        const clicked = nodes.find(n => {
            const dx = n.x - mouseX;
            const dy = n.y - mouseY;
            return Math.sqrt(dx * dx + dy * dy) <= 18;
        });

        if (clicked) {
            selectedNode = clicked;
            inspectNode(clicked);
            draw();
        }
    });
}

function inspectNode(node) {
    const body = document.getElementById("inspector-body");
    let html = `
        <div class="prop-group">
            <span class="prop-label">Entity ID</span>
            <span class="prop-val font-mono">${node.id}</span>
        </div>
        <div class="prop-group">
            <span class="prop-label">Clinical Type</span>
            <span class="prop-val">${node.label}</span>
        </div>
        <div class="prop-group">
            <span class="prop-label">Name</span>
            <span class="prop-val">${node.name}</span>
        </div>
    `;

    for (let key in node) {
        if (!["id", "label", "name", "x", "y"].includes(key)) {
            html += `
                <div class="prop-group">
                    <span class="prop-label">${key.replace("_", " ")}</span>
                    <span class="prop-val">${node[key]}</span>
                </div>
            `;
        }
    }

    body.innerHTML = html;
}

// Polypharmacy Risk Checker
async function runPolypharmacyCheck() {
    const patientId = document.getElementById("patient-select").value;
    try {
        const res = await fetch(`/api/polypharmacy-check?patient_id=${patientId}`);
        const data = await res.json();

        const container = document.getElementById("poly-results-container");
        if (data.alerts.length === 0) {
            container.innerHTML = `<p class="text-muted">No adverse drug-drug contraindications detected for this patient.</p>`;
            return;
        }

        let html = `
            <table class="table">
                <thead>
                    <tr>
                        <th>Patient</th>
                        <th>Prescribed Drug 1</th>
                        <th>Prescribed Drug 2</th>
                        <th>Adverse Risk Hazard</th>
                        <th>Contraindication Score</th>
                    </tr>
                </thead>
                <tbody>
        `;

        data.alerts.forEach(item => {
            html += `
                <tr>
                    <td><strong>${item.patient}</strong></td>
                    <td class="font-mono">${item.drug1}</td>
                    <td class="font-mono">${item.drug2}</td>
                    <td><span class="badge badge-critical">${item.risk}</span></td>
                    <td><strong>${item.score} / 10</strong></td>
                </tr>
            `;
        });

        html += `</tbody></table>`;
        container.innerHTML = html;
    } catch (e) {
        console.error("Error running polypharmacy check:", e);
    }
}

// Multi-Hop Contact Tracing
async function runContactTrace() {
    const riskId = document.getElementById("outbreak-select").value;
    try {
        const res = await fetch(`/api/contact-trace?risk_id=${riskId}`);
        const data = await res.json();

        document.getElementById("trace-impact-count").textContent = data.exposed_count;
        document.getElementById("trace-cypher-code").textContent = data.cypher_query;

        const container = document.getElementById("trace-table-container");
        if (data.exposed_nodes.length === 0) {
            container.innerHTML = `<p class="text-muted">No downstream exposure paths found.</p>`;
            return;
        }

        let html = `
            <table class="table">
                <thead>
                    <tr>
                        <th>Entity ID</th>
                        <th>Type</th>
                        <th>Name</th>
                        <th>Exposure Traversal Distance</th>
                    </tr>
                </thead>
                <tbody>
        `;

        data.exposed_nodes.forEach(item => {
            html += `
                <tr>
                    <td class="font-mono">${item.id}</td>
                    <td><span class="badge ${item.label === 'Patient' ? 'badge-critical' : 'badge-high'}">${item.label}</span></td>
                    <td>${item.name}</td>
                    <td><strong>${item.distance} Hop(s)</strong></td>
                </tr>
            `;
        });

        html += `</tbody></table>`;
        container.innerHTML = html;
    } catch (e) {
        console.error("Error running contact trace:", e);
    }
}

// Cypher Query Explorer
async function loadCypherQueries() {
    try {
        const res = await fetch("/api/cypher-queries");
        const data = await res.json();

        const container = document.getElementById("queries-container");
        let html = "";

        data.queries.forEach(q => {
            html += `
                <div class="query-card">
                    <h4>${q.name}</h4>
                    <p>${q.description}</p>
                    <pre><code class="language-cypher">${q.cypher}</code></pre>
                </div>
            `;
        });

        container.innerHTML = html;
    } catch (e) {
        console.error("Error loading queries:", e);
    }
}

// Database Seeding Handler
async function handleSeed() {
    const btn = document.getElementById("seed-btn");
    btn.disabled = true;
    btn.textContent = "Seeding CognoDB Cloud...";

    try {
        const res = await fetch("/api/seed", { method: "POST" });
        const data = await res.json();
        alert(data.message);
        fetchStats();
        loadGraph();
    } catch (e) {
        alert("Seeding request failed: " + e.message);
    } finally {
        btn.disabled = false;
        btn.innerHTML = `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 12a9 9 0 0 0-9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/><path d="M3 12a9 9 0 0 0 9 9 9.75 9.75 0 0 0 6.74-2.74L21 16"/><path d="M16 16h5v5"/></svg> Seed CognoDB Graph`;
    }
}
