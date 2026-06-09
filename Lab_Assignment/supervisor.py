"""Supervisor Agent - điều phối các Worker agents.

Supervisor nhận câu hỏi từ người dùng, quyết định worker nào cần gọi,
dispatch song song qua LangGraph Send API, và tổng hợp kết quả.
"""

from __future__ import annotations

import json
import logging
from typing import Annotated, TypedDict

from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.constants import Send
from langgraph.graph import END, START, StateGraph

from common.llm import get_llm

logger = logging.getLogger(__name__)


def _last_wins(a: str, b: str) -> str:
    return b if b else a


class WorkState(TypedDict):
    question: str
    supervisor_analysis: str
    needs_legal: bool
    needs_tax: bool
    needs_compliance: bool
    legal_result: Annotated[str, _last_wins]
    tax_result: Annotated[str, _last_wins]
    compliance_result: Annotated[str, _last_wins]
    final_answer: str


async def supervisor_analyze(state: WorkState) -> dict:
    """Supervisor phân tích câu hỏi và xác định workers cần gọi."""
    logger.info("Supervisor analyzing question")
    llm = get_llm()
    messages = [
        SystemMessage(
            content=(
                "You are a senior legal supervisor. Analyze the question and decide "
                "which specialist workers are needed. Keep analysis concise."
            )
        ),
        HumanMessage(content=state["question"]),
    ]
    result = await llm.ainvoke(messages)
    return {"supervisor_analysis": result.content}


async def supervisor_route(state: WorkState) -> dict:
    """Supervisor quyết định routing dựa trên câu hỏi."""
    llm = get_llm()
    messages = [
        SystemMessage(
            content=(
                'You are a routing expert. Reply with ONLY valid JSON:\n'
                '{"needs_legal": <true|false>, "needs_tax": <true|false>, '
                '"needs_compliance": <true|false>}\n\n'
                'needs_legal=true -> contract, tort, litigation\n'
                'needs_tax=true -> tax, IRS, revenue\n'
                'needs_compliance=true -> SEC, SOX, regulation'
            )
        ),
        HumanMessage(content=state["question"]),
    ]
    result = await llm.ainvoke(messages)
    raw = result.content.strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
        raw = raw.strip()
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        parsed = {"needs_legal": True, "needs_tax": True, "needs_compliance": True}
    logger.info("Route decision: %s", parsed)
    return {
        "needs_legal": bool(parsed.get("needs_legal", False)),
        "needs_tax": bool(parsed.get("needs_tax", False)),
        "needs_compliance": bool(parsed.get("needs_compliance", False)),
    }


def route_to_workers(state: WorkState) -> list[Send]:
    """Dispatch workers song song dựa trên routing flags."""
    sends: list[Send] = []
    if state.get("needs_legal"):
        sends.append(Send("legal_worker", state))
    if state.get("needs_tax"):
        sends.append(Send("tax_worker", state))
    if state.get("needs_compliance"):
        sends.append(Send("compliance_worker", state))
    if not sends:
        sends.append(Send("supervisor_finalize", state))
    return sends


async def legal_worker(state: WorkState) -> dict:
    """Worker chuyên về luật hợp đồng và dân sự."""
    logger.info("Legal worker starting")
    llm = get_llm()
    prompt = f"""You are a corporate litigation attorney. Analyze:

Question: {state['question']}
Context: {state.get('supervisor_analysis', 'N/A')}

Cover: contract law, tort law, liability, remedies.
Be specific about statutes and case law. Keep under 200 words."""
    result = await llm.ainvoke([HumanMessage(content=prompt)])
    return {"legal_result": result.content}


async def tax_worker(state: WorkState) -> dict:
    """Worker chuyên về luật thuế."""
    logger.info("Tax worker starting")
    llm = get_llm()
    prompt = f"""You are a tax attorney/CPA. Analyze:

Question: {state['question']}
Context: {state.get('supervisor_analysis', 'N/A')}

Cover: tax evasion vs avoidance, IRS penalties, FBAR/FATCA, 
criminal vs civil consequences. Keep under 200 words."""
    result = await llm.ainvoke([HumanMessage(content=prompt)])
    return {"tax_result": result.content}


async def compliance_worker(state: WorkState) -> dict:
    """Worker chuyên về regulatory compliance."""
    logger.info("Compliance worker starting")
    llm = get_llm()
    prompt = f"""You are a compliance officer. Analyze:

Question: {state['question']}
Context: {state.get('supervisor_analysis', 'N/A')}

Cover: SEC, SOX, FCPA, AML, GDPR/CCPA, corporate governance.
Be specific about regulations and penalties. Keep under 200 words."""
    result = await llm.ainvoke([HumanMessage(content=prompt)])
    return {"compliance_result": result.content}


async def supervisor_finalize(state: WorkState) -> dict:
    """Supervisor tổng hợp kết quả từ tất cả workers."""
    logger.info("Supervisor finalizing")
    llm = get_llm()
    sections = []
    if state.get("supervisor_analysis"):
        sections.append(f"## SUPERVISOR ANALYSIS\n{state['supervisor_analysis']}")
    if state.get("legal_result"):
        sections.append(f"## LEGAL ANALYSIS\n{state['legal_result']}")
    if state.get("tax_result"):
        sections.append(f"## TAX ANALYSIS\n{state['tax_result']}")
    if state.get("compliance_result"):
        sections.append(f"## COMPLIANCE ANALYSIS\n{state['compliance_result']}")
    combined = "\n\n---\n\n".join(sections)
    messages = [
        SystemMessage(
            content="Synthesize the following analyses into a comprehensive final answer. "
                    "Be concise and well-structured. End with a disclaimer."
        ),
        HumanMessage(content=combined),
    ]
    result = await llm.ainvoke(messages)
    return {"final_answer": result.content}


def build_supervisor_graph():
    """Xây dựng Supervisor-Workers graph."""
    graph = StateGraph(WorkState)
    graph.add_node("supervisor_analyze", supervisor_analyze)
    graph.add_node("supervisor_route", supervisor_route)
    graph.add_node("legal_worker", legal_worker)
    graph.add_node("tax_worker", tax_worker)
    graph.add_node("compliance_worker", compliance_worker)
    graph.add_node("supervisor_finalize", supervisor_finalize)
    graph.add_edge(START, "supervisor_analyze")
    graph.add_edge("supervisor_analyze", "supervisor_route")
    graph.add_conditional_edges(
        "supervisor_route",
        route_to_workers,
        ["legal_worker", "tax_worker", "compliance_worker", "supervisor_finalize"],
    )
    graph.add_edge("legal_worker", "supervisor_finalize")
    graph.add_edge("tax_worker", "supervisor_finalize")
    graph.add_edge("compliance_worker", "supervisor_finalize")
    graph.add_edge("supervisor_finalize", END)
    return graph.compile()
