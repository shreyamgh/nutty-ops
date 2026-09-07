# Nutty Ops: Enterprise Agentic ERP & Operational Backbone

[![FastAPI](https://img.shields.io/badge/FastAPI-0.136-009688.svg?style=flat&logo=FastAPI&logoColor=white)](https://fastapi.tiangolo.com)
[![Next.js](https://img.shields.io/badge/Next.js-16.2-black.svg?style=flat&logo=next.js&logoColor=white)](https://nextjs.org)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-336791.svg?style=flat&logo=postgresql&logoColor=white)](https://www.postgresql.org)
[![MCP](https://img.shields.io/badge/Model_Context_Protocol-2024--11--05-blue.svg?style=flat)](https://modelcontextprotocol.io)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

**Nutty Ops** is a modular enterprise resource planning (ERP) system, operational data backbone, and **Model Context Protocol (MCP)** server engineered for clean-label food manufacturing, smallholder agricultural cluster sourcing, and multi-channel fulfillment.

Built from the ground up with **strict double-entry accounting guarantees**, transactional concurrency locking (`SELECT FOR UPDATE`), automated Bill of Materials (BOM) costing, and native agentic AI interfaces.

---

## High-Level Architecture

```text
                               ┌────────────────────────────────────────────────────────┐
                               │               ENTERPRISE AI CLIENTS                    │
                               │  Claude Desktop • Cursor • Custom LangGraph Agents     │
                               └───────────────────────────┬────────────────────────────┘
                                                           │ (JSON-RPC 2.0 / stdio / HTTP)
                                                           ▼
                               ┌────────────────────────────────────────────────────────┐
                               │            NUTTY OPS MCP SERVER (2024-11-05)           │
                               │  • get_financial_overview    • check_bom_requirements  │
                               │  • execute_production_run    • query_batch_traceability│
                               │  • inward_farmer_groundnuts  • dispatch_sales_order    │
                               └───────────────────────────┬────────────────────────────┘
                                                           │
                                                           ▼
 ┌──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┐
 │                                              CORE ERP ENGINE (FastAPI)                                               │
 ├──────────────────────────┬──────────────────────────┬──────────────────────────┬─────────────────────────────────────┤
 │    SUPPLY & FARMERS      │      MANUFACTURING       │      SALES & ORDERS      │       FINANCE & GENERAL LEDGER      │
 │ • Farmgate Weighment     │ • Active BOM Recipes     │ • Draft -> Approved      │ • Double-Entry Journal Engine       │
 │ • Moisture Deductions    │ • Dynamic Material Recs  │ • FEFO/FIFO Reservations │ • Reconciled Subledgers (AR & AP)   │
 │ • Digital Passbooks      │ • Direct Labor (SHGs)    │ • Full/Partial Dispatch  │ • Automated Sales & COGS Postings   │
 │ • Direct Farmer Payouts  │ • Expiry & Batch Codes   │ • Payment Collection     │ • Live Trial Balance, P&L & BS      │
 └──────────────────────────┴──────────────────────────┴──────────────────────────┴─────────────────────────────────────┘
                                                           │
                                                           ▼
                               ┌────────────────────────────────────────────────────────┐
                               │             DATA PERSISTENCE & CONCURRENCY             │
                               │     PostgreSQL 16 • SQLAlchemy 2.0 • Alembic           │
                               │     Row-Level Locking • Advisory Locks • Full Audit    │
                               └────────────────────────────────────────────────────────┘
```

---

## Model Context Protocol (MCP) Integration

Nutty Ops natively implements the open **Model Context Protocol (MCP)** specification (`2024-11-05`). It exposes its transactional enterprise database as standardized tools that autonomous LLMs can inspect, reason over, and execute with strict schema validation.

### Connecting to Claude Desktop or Cursor

Add the following block to your `claude_desktop_config.json` (macOS: `~/Library/Application Support/Claude/claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "nutty-ops": {
      "command": "/Users/shreyamsingh/nutty-ops/backend/venv/bin/python",
      "args": ["-m", "app.mcp.server"],
      "cwd": "/Users/shreyamsingh/nutty-ops/backend",
      "env": {
        "DATABASE_URL": "postgresql://postgres:postgres@localhost:5432/nutty_ops"
      }
    }
  }
}
```

### Exposed Enterprise Tools

| Tool Name | Parameters | Description |
| :--- | :--- | :--- |
| `get_financial_overview` | `{}` | Returns real-time Trial Balance, Income Statement (Revenue, COGS, Net Margin), and Balance Sheet, verifying mathematical balance. |
| `check_bom_material_requirements` | `product_sku`, `planned_quantity` | Calculates ingredient requirements against current warehouse stock and identifies shortages before running a batch. |
| `execute_production_run` | `batch_code`, `product_sku`, `quantity`, `supervisor_name` | Atomically consumes raw materials from warehouse stock, updates finished goods, and calculates manufactured unit cost. |
| `query_batch_traceability` | `batch_code` | Returns complete farmgate origin story, women SHG community processing notes, and CSIR-NABL lab safety clearance. |
| `inward_farmer_groundnuts` | `receipt_number`, `farmer_code`, `gross_weight_kg`, `rate_per_kg` | Inwards smallholder harvest, applies moisture deductions, updates inventory, and posts `Dr 1200 Inventory / Cr 2000 AP`. |
| `dispatch_sales_order` | `order_number` | Dispatches approved/reserved orders, updates inventory batch allocations, and atomically records Revenue and COGS journals. |

---

## Core Functional Modules

### 1. General Ledger & Double-Entry Accounting
* **Immutable Journal Architecture:** All financial transactions generate auto-sequenced entries (`JE-000001`+), enforcing strict debit/credit equality.
* **Automated Event Postings:**
  * **Procurement / Inward GRN:** `Dr 1200 Inventory` / `Cr 2000 Accounts Payable`
  * **Supplier Payout:** `Dr 2000 Accounts Payable` / `Cr 1010 Bank`
  * **Direct Processing Labor:** `Dr 1200 Inventory` / `Cr 2000 Accounts Payable`
  * **Order Dispatch:** `Dr 1100 Accounts Receivable` / `Cr 4000 Sales Revenue` and `Dr 5000 COGS` / `Cr 1200 Inventory`
  * **Customer Payment Collection:** `Dr 1010 Bank` / `Cr 1100 Accounts Receivable`
* **Audit Reports:** Real-time generation of **Trial Balance**, **Profit & Loss**, and **Balance Sheet** (`Assets = Liabilities + Equity + Retained Earnings`).

### 2. BOM-Driven Manufacturing & Dynamic Costing
* **Recursive Recipe Breakdown:** When producing a finished good, the engine queries the active Bill of Materials (BOM) to verify stock across all ingredients (raw peanuts, glass jars, lids, labels).
* **Dynamic Inventory Valuation:** Computes finished goods unit cost from actual weighted-average procurement costs of raw ingredients plus direct processing labor.
* **Batch Tracking & FEFO:** Every batch receives an auto-sequenced batch code, manufacturing date, and expiry date.

### 3. Smallholder Farmer Sourcing & Cluster Management
* **Farmgate Inward Weighment:** Records gross crop weight, moisture %, deductions, and price per kg.
* **Farmer Passbooks:** Maintains individual accounts for rural smallholders, tracking cumulative harvest supplied, direct payments disbursed, and outstanding dues.

### 4. Women Self-Help Group (SHG) Labor Capitalization
* **Decentralized Job-Work:** Tracks primary shelling, sorting, and secondary roasting/packing jobs executed by partner Women SHGs.
* **Direct Labor Capitalization:** Direct labor costs are capitalized directly into inventory valuation (`Dr 1200 Inventory / Cr 2000 AP`), reflecting true manufactured cost per jar.

### 5. Clean-Label Traceability & CSIR-NABL Lab Vault
* **Public QR Endpoint:** Consumers scanning the QR code on a jar are routed to `https://nuttyops.in/trace/{batch_code}`.
* **Quality Parameters:** Certifies zero palm oil, zero artificial preservatives, aflatoxin levels (< 10 ppb FSSAI compliance), and natural protein percentage with direct links to official lab report PDFs.

---

## Technology Stack

* **Backend:** Python 3.12, FastAPI, SQLAlchemy 2.0, PostgreSQL 16, Pydantic v2, Alembic
* **Frontend:** Next.js 16 (App Router), Tailwind CSS v4, shadcn/ui, Lucide Icons, Recharts
* **AI & Protocols:** Model Context Protocol (MCP 2024-11-05), JSON-RPC 2.0, LangGraph / AgentCore compatible

---

## Local Development & Testing

### 1. Backend Setup
```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Run migrations
alembic upgrade head

# Start FastAPI server
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend Setup
```bash
cd frontend
npm install
npm run dev
# Open http://localhost:3000
```

### 3. Automated Test Suite
Nutty Ops includes three end-to-end integration test suites verifying the database, accounting equation, and MCP interfaces:

```bash
cd backend
source venv/bin/activate

# 1. Full Company Cycle: Procurement -> GRN -> Manufacturing -> Dispatch -> Payment -> GL
python3 scripts/test_end_to_end_cycle.py

# 2. Farmer Sourcing, SHG Labor & CSIR-NABL Quality Traceability
python3 scripts/test_features_1_2_3.py

# 3. Model Context Protocol (MCP) Server & Copilot Agent Handshake
python3 scripts/test_mcp_server.py
```

---

## License
MIT License. Built for enterprise and forward-deployed engineering reference.
