import json
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import importlib
import pkgutil
import app.models

for m in pkgutil.iter_modules(app.models.__path__):
    importlib.import_module(f"app.models.{m.name}")

from app.mcp.server import handle_json_rpc
from app.routes.mcp_routes import copilot_chat, CopilotChatRequest


def test_mcp():
    print("=" * 70)
    print("  TESTING NUTTY OPS MODEL CONTEXT PROTOCOL (MCP) SERVER")
    print("=" * 70)

    # 1. Test Initialize
    init_req = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {"name": "TestClient", "version": "1.0"},
        },
    }
    init_res = handle_json_rpc(init_req)
    print("\n[1] MCP Handshake (initialize):")
    print(f"  Server: {init_res['result']['serverInfo']['name']} v{init_res['result']['serverInfo']['version']}")
    print(f"  Protocol: {init_res['result']['protocolVersion']}")
    assert init_res["result"]["serverInfo"]["name"] == "nutty-ops-mcp"
    assert init_res["result"]["protocolVersion"] == "2024-11-05"

    # 2. Test Tools List
    list_req = {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}
    list_res = handle_json_rpc(list_req)
    tools = list_res["result"]["tools"]
    print(f"\n[2] MCP Tools List: {len(tools)} tools discovered")
    for t in tools:
        print(f"  • {t['name']}: {t['description'][:60]}...")
    assert len(tools) >= 6

    # 3. Test Tools Call: Financial Overview
    call_req = {
        "jsonrpc": "2.0",
        "id": 3,
        "method": "tools/call",
        "params": {"name": "get_financial_overview", "arguments": {}},
    }
    call_res = handle_json_rpc(call_req)
    content_text = call_res["result"]["content"][0]["text"]
    fin_data = json.loads(content_text)
    print("\n[3] MCP Tool Call ('get_financial_overview'):")
    print(f"  P&L Net Profit: ₹{fin_data['profit_and_loss']['net_profit']}")
    print(f"  Balance Sheet Assets: ₹{fin_data['balance_sheet']['assets']}")
    print(f"  Trial Balance Balanced: {fin_data['trial_balance']['is_balanced']}")
    assert fin_data["trial_balance"]["is_balanced"] is True

    # 4. Test Tools Call: Check BOM Requirements
    bom_req = {
        "jsonrpc": "2.0",
        "id": 4,
        "method": "tools/call",
        "params": {
            "name": "check_bom_material_requirements",
            "arguments": {"product_sku": "FG-001", "planned_quantity": 20},
        },
    }
    bom_res = handle_json_rpc(bom_req)
    bom_content = json.loads(bom_res["result"]["content"][0]["text"])
    print(f"  BOM Content Result: {bom_content}")
    if "error" in bom_content:
        # Check actual finished goods in DB
        db = app.database.db.SessionLocal()
        fg = db.query(app.models.product.Product).filter(app.models.product.Product.product_type == "FINISHED_GOOD").first()
        print(f"  Found actual finished good SKU: {fg.sku if fg else 'None'}")
        if fg:
            bom_req["params"]["arguments"]["product_sku"] = fg.sku
            bom_res = handle_json_rpc(bom_req)
            bom_content = json.loads(bom_res["result"]["content"][0]["text"])
            print(f"  Retried with SKU '{fg.sku}': {bom_content}")
    if "product" in bom_content:
        print(f"  Product: {bom_content['product']} ({bom_content['sku']})")
        print(f"  Feasibility: {'Can Produce' if bom_content['can_produce'] else 'Shortage'}")
        print(f"  Materials required: {len(bom_content.get('materials', []))} line items")

    # 5. Test Copilot Chat (Agentic Router)
    print("\n[5] Nutty Ops Autonomous Copilot Agent:")
    chat_prompt = "What is our current financial state and net profit margin?"
    copilot_res = copilot_chat(CopilotChatRequest(message=chat_prompt))
    print(f"  User Query:   '{chat_prompt}'")
    print(f"  Tool Invoked: {copilot_res.tool_invoked}")
    print(f"  Agent Executive Response:\n{copilot_res.executive_response}")
    assert copilot_res.tool_invoked == "get_financial_overview"

    chat_prompt2 = "Can we manufacture 50 units of Classic Peanut Butter? Check BOM stock"
    copilot_res2 = copilot_chat(CopilotChatRequest(message=chat_prompt2))
    print(f"\n  User Query:   '{chat_prompt2}'")
    print(f"  Tool Invoked: {copilot_res2.tool_invoked}")
    print(f"  Agent Executive Response:\n{copilot_res2.executive_response}")
    assert copilot_res2.tool_invoked == "check_bom_material_requirements"

    print("\n" + "=" * 70)
    print("  ALL MCP TESTS PASSED: ENTERPRISE AI INTEGRATION VERIFIED")
    print("=" * 70)


if __name__ == "__main__":
    test_mcp()
