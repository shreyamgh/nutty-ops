# Forward Deployed AI Engineer Portfolio & Case Study
**Candidate:** Shreyam Singh  
**Location:** Pune, India *(Open to Global Relocation: UK, Europe, UAE, APAC & Remote)*  
**GitHub:** [github.com/shreyamgh](https://github.com/shreyamgh) • [github.com/shreyamgh/nutty-ops](https://github.com/shreyamgh/nutty-ops)  
**Target Roles:** Forward Deployed Engineer (FDE), Forward Deployed AI Engineer, Enterprise AI Solutions Architect  

---

## Executive Summary
Systems Integration and Backend Engineer with **4+ years of experience** deploying mission-critical platforms in high-stakes environments (Healthcare IT, C-DAC, and Small-Batch Manufacturing). Specializes in bridging messy real-world operational data with **agentic AI architectures** using the **Model Context Protocol (MCP)**, double-entry financial accounting, and transactional data pipelines.

---

## Flagship Project: Nutty Ops — Agentic Enterprise ERP & MCP Server
*Live Codebase & Architecture:* [`github.com/shreyamgh/nutty-ops`](https://github.com/shreyamgh/nutty-ops)  
*Tech Stack:* Python 3.12, FastAPI, PostgreSQL 16, SQLAlchemy 2.0, Pydantic v2, Alembic, Next.js 16, Model Context Protocol (MCP 2024-11-05), JSON-RPC 2.0.

### 1. The Client Problem ("Client Zero")
Small-to-midsize manufacturing enterprises and agricultural clusters face operational chaos:
* Procurement from rural smallholders is tracked in paper slips with disputed moisture deductions.
* Processing labor (decentralized Women Self-Help Groups) is unrecorded or treated as indirect overhead rather than capitalized into inventory valuation.
* General Ledgers drift from physical inventory movements, causing inaccurate gross margin and inventory asset reports.
* Off-the-shelf AI chatbots fail because they lack structured, transactional tool-calling interfaces into underlying ERP databases.

### 2. The Systems Engineering Architecture
I architected **Nutty Ops** as an operational data backbone and agent-ready backend:
* **Double-Entry General Ledger Engine:** Enforces mathematical debit/credit equality across auto-sequenced journals (`JE-000001`+). Operational events (GRN inward, batch run, order dispatch) atomically execute subledger and GL postings with PostgreSQL transaction isolation (`with_for_update`).
* **Automated Cost of Goods Sold (COGS):** Finished goods unit costs (`₹68.49/jar`) are derived dynamically from weighted-average procurement costs of raw ingredients plus direct processing labor.
* **Farmgate Sourcing & Passbooks:** Tracks gross weight, moisture %, deductions, and maintains digital passbooks for rural smallholders.
* **Direct Labor Capitalization:** Capitalizes processing labor by Women SHGs into finished goods inventory assets (`Dr 1200 Inventory / Cr 2000 AP`).
* **CSIR-NABL Lab Vault & Consumer Traceability:** Implements public QR code endpoints (`/trace/{batch_code}`) certifying 0% palm oil, aflatoxin safety (< 10 ppb), and protein percentage.

### 3. The Agentic AI Deployment (Model Context Protocol)
Rather than a superficial chat wrapper, I engineered a **Model Context Protocol (MCP)** server adhering to the `2024-11-05` specification:
* **JSON-RPC 2.0 Handshake:** Dual runtime support via `stdio` (compatible with Claude Desktop, Cursor, and LangChain) and REST/HTTP (`/mcp/rpc`).
* **Enterprise Tool Registry:** Exposes 6 transactional tools (`get_financial_overview`, `check_bom_material_requirements`, `execute_production_run`, `inward_farmer_groundnuts`, `dispatch_sales_order`, `query_batch_traceability`).
* **Autonomous Operations Copilot:** Built an agentic dispatcher that parses operator intent, validates arguments via Pydantic, queries live PostgreSQL state, and returns audit-ready executive responses with live payload inspection.

### 4. Measurable Engineering Outcomes
* **Zero Ledger Drift:** Reconciled 100% of operational movements (Procurement -> Manufacturing -> Dispatch -> Collection) with zero discrepancy in Trial Balance and Balance Sheet (`Assets = Liabilities + Equity`).
* **Sub-100ms Tool Execution:** High-throughput MCP tool execution against local PostgreSQL.
* **Full Production Test Harness:** Verified with three end-to-end integration test suites (`test_end_to_end_cycle.py`, `test_features_1_2_3.py`, `test_mcp_server.py`).

---

## Previous Enterprise Experience: C-DAC & Public Sector Healthcare Integration
* **Role:** Enterprise Systems Integration & Backend Engineer
* **Scope:** Hospital Management Information Systems (HMIS), Electronic Health Records (EHR), and Laboratory Information Systems (LIS) for state healthcare institutions.
* **Key Achievements:**
  * Interfaced automated diagnostic laboratory machinery with central hospital databases using HL7/FHIR messaging protocols.
  * Executed complex legacy database migrations with zero downtime for clinical departments.
  * Embedded directly with non-technical stakeholders (clinicians, hospital directors, administrative heads) to translate operational clinical workflows into hardened technical specifications.

---

## Why This Maps to Forward Deployed AI Roles

| FDE Requirement (Cohere, Palantir, Scale AI) | Proven Track Record in Candidate Profile |
| :--- | :--- |
| **Customer-Embedded Engineering** | 4+ years embedding directly with enterprise operators and non-technical stakeholders (C-DAC clinicians, manufacturing managers). |
| **Production Data & Backend Architecture** | Architected full ACID-compliant double-entry ERP with row-level locking, complex SQL migrations, and subledger reconciliation. |
| **Model Context Protocol (MCP) & Tool Calling** | Built protocol-compliant MCP server (`2024-11-05`) with JSON-RPC 2.0, enabling LLMs to safely query and execute database transactions. |
| **Financial & Operational Fluency** | Speaks the language of CFOs and Operations VPs: Gross Margin, COGS, Working Capital, Trial Balance, Bill of Materials, and FEFO Expiry. |
| **Deployment & Hardening** | Full-stack proficiency (FastAPI, Next.js, Docker, PostgreSQL) with automated end-to-end regression testing. |
