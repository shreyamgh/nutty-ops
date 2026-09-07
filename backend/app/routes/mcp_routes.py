from typing import Any, Dict
from fastapi import APIRouter, status
from pydantic import BaseModel

from app.mcp.server import handle_json_rpc
from app.mcp.tools import MCP_TOOLS, execute_tool

router = APIRouter(
    prefix="/mcp",
    tags=["Model Context Protocol (MCP) & AI Copilot"],
)


class JsonRpcRequest(BaseModel):
    jsonrpc: str = "2.0"
    id: int | str = 1
    method: str
    params: Dict[str, Any] = {}


class ToolCallRequest(BaseModel):
    arguments: Dict[str, Any] = {}


class CopilotChatRequest(BaseModel):
    message: str


class CopilotChatResponse(BaseModel):
    user_query: str
    tool_invoked: str | None
    tool_input: Dict[str, Any] | None
    tool_output: Any | None
    executive_response: str


@router.get("/tools", summary="List Available MCP Enterprise Tools")
def list_mcp_tools():
    return {
        "protocol": "Model Context Protocol (2024-11-05)",
        "server": "nutty-ops-mcp",
        "version": "1.0.0",
        "tools": MCP_TOOLS,
    }


@router.post("/rpc", summary="JSON-RPC 2.0 MCP Endpoint")
def handle_rpc(payload: JsonRpcRequest):
    return handle_json_rpc(payload.model_dump())


@router.post("/tools/{tool_name}", summary="Direct MCP Tool Invocation")
def invoke_mcp_tool(tool_name: str, payload: ToolCallRequest):
    output = execute_tool(name=tool_name, arguments=payload.arguments)
    return {
        "tool": tool_name,
        "arguments": payload.arguments,
        "result": output,
    }


@router.post(
    "/copilot/chat",
    response_model=CopilotChatResponse,
    summary="Nutty Ops Autonomous Operations Copilot",
)
def copilot_chat(payload: CopilotChatRequest):
    """
    Intelligent Agentic Dispatcher:
    Routes natural-language operator commands to the appropriate MCP tool,
    executes against live ERP state, and generates an audit-ready executive answer.
    """
    q = payload.message.lower()

    # 1. Route to Financial Overview
    if any(w in q for w in ["finance", "financial", "balance sheet", "p&l", "profit", "trial balance", "revenue", "cogs", "cash", "bank"]):
        tool_name = "get_financial_overview"
        tool_args = {}
        res = execute_tool(tool_name, tool_args)

        resp_text = (
            f"Financial Audit Complete:\n"
            f"• Net Profit: ₹{res['profit_and_loss']['net_profit']:,.2f} "
            f"(Revenue: ₹{res['profit_and_loss']['operating_revenue']:,.2f}, COGS: ₹{res['profit_and_loss']['cogs_expenses']:,.2f})\n"
            f"• Total Assets: ₹{res['balance_sheet']['assets']:,.2f} "
            f"(Liabilities: ₹{res['balance_sheet']['liabilities']:,.2f}, Equity: ₹{res['balance_sheet']['equity_and_earnings']:,.2f})\n"
            f"• Double-Entry General Ledger: {'Balanced' if res['trial_balance']['is_balanced'] else 'Unbalanced'}"
        )
        return CopilotChatResponse(
            user_query=payload.message,
            tool_invoked=tool_name,
            tool_input=tool_args,
            tool_output=res,
            executive_response=resp_text,
        )

    # 2. Route to BOM Feasibility Check
    elif any(w in q for w in ["bom", "can we produce", "can we make", "feasibility", "raw material", "sufficient", "check stock"]):
        tool_name = "check_bom_material_requirements"
        tool_args = {"product_sku": "FG-001", "planned_quantity": 50}
        res = execute_tool(tool_name, tool_args)

        if "error" in res:
            resp_text = f"Feasibility check failed: {res['error']}"
        else:
            status_str = "FEASIBLE - All ingredients sufficient" if res["can_produce"] else "DEFICIT - Requires procurement"
            resp_text = (
                f"BOM Feasibility Analysis for {res['planned_quantity']} units of {res['product']} ({res['sku']}):\n"
                f"Status: {status_str}\n"
                + "\n".join(
                    f"• {m['material']}: Need {m['needed']} {m['unit']} (Available: {m['available_in_warehouse']} {m['unit']}) - {'OK' if m['sufficient_stock'] else 'INSUFFICIENT'}"
                    for m in res.get("materials", [])
                )
            )
        return CopilotChatResponse(
            user_query=payload.message,
            tool_invoked=tool_name,
            tool_input=tool_args,
            tool_output=res,
            executive_response=resp_text,
        )

    # 3. Route to Batch Traceability
    elif any(w in q for w in ["trace", "batch", "nabl", "lab", "aflatoxin", "certificate", "quality", "clean label"]):
        # Extract potential batch code from query or default to latest
        words = payload.message.split()
        code = next((w for w in words if "BATCH" in w.upper()), "BATCH-E2E-06B395")
        tool_name = "query_batch_traceability"
        tool_args = {"batch_code": code}
        res = execute_tool(tool_name, tool_args)

        if "error" in res:
            resp_text = f"Traceability search failed: {res['error']}"
        else:
            resp_text = (
                f"Verified Batch Provenance for {res.get('batch_code')}:\n"
                f"• Product: {res.get('product_name')} ({res.get('product_sku')})\n"
                f"• Origin: {res.get('origin_story')}\n"
                f"• Processing: {res.get('processing_community')}\n"
                f"• CSIR-NABL Lab Status: {res.get('aflatoxin_status')} • {res.get('protein_content')}\n"
                f"• Clean-Label Verified: {'YES - 0% Palm Oil' if res.get('clean_label_verified') else 'NO'}"
            )
        return CopilotChatResponse(
            user_query=payload.message,
            tool_invoked=tool_name,
            tool_input=tool_args,
            tool_output=res,
            executive_response=resp_text,
        )

    # 4. Default fallback: explain capabilities
    else:
        return CopilotChatResponse(
            user_query=payload.message,
            tool_invoked=None,
            tool_input=None,
            tool_output=None,
            executive_response=(
                "Nutty Ops MCP Copilot online. I can execute real-time operations across your enterprise:\n"
                "1. 'Check our latest financial statements & P&L margin'\n"
                "2. 'Can we produce 50 jars of Classic Peanut Butter? Check BOM stock'\n"
                "3. 'Trace batch BATCH-E2E-06B395 for CSIR-NABL lab reports & farmer origin'"
            ),
        )
