"""Supervisor-Workers Pattern - Legal Advisory System

Kiến trúc Supervisor-Workers:
- Supervisor: phân tích câu hỏi, routing, tổng hợp kết quả
- Worker 1 (Legal): luật hợp đồng, dân sự
- Worker 2 (Tax): luật thuế
- Worker 3 (Compliance): regulatory compliance

Các workers chạy SONG SONG qua LangGraph Send API.
"""

import asyncio
import logging
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from dotenv import load_dotenv

from Lab_Assignment.supervisor import build_supervisor_graph

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)

QUESTIONS = [
    "If a company breaks a contract and avoids taxes, what are the legal consequences?",
    "A tech startup shared user data without consent and failed to report overseas revenue.",
    "What are the compliance requirements for a fintech company under SEC regulations?",
]


async def run_single(question: str, index: int) -> None:
    """Chạy Supervisor-Workers cho một câu hỏi."""
    print("\n" + "=" * 70)
    print(f"TEST #{index}: Supervisor-Workers Pattern")
    print("=" * 70)
    print(f"Question: {question}\n")

    graph = build_supervisor_graph()
    result = await graph.ainvoke({
        "question": question,
        "supervisor_analysis": "",
        "needs_legal": False,
        "needs_tax": False,
        "needs_compliance": False,
        "legal_result": "",
        "tax_result": "",
        "compliance_result": "",
        "final_answer": "",
    })

    print("\n" + "=" * 70)
    print("FINAL ANSWER")
    print("=" * 70)
    print(result["final_answer"])
    print("=" * 70)


async def main():
    load_dotenv()
    print("=" * 70)
    print("SUPERVISOR-WORKERS LEGAL ADVISORY SYSTEM")
    print("=" * 70)
    print(f"\nWorkers: Legal, Tax, Compliance")
    print(f"Parallel execution via LangGraph Send API\n")

    for i, q in enumerate(QUESTIONS, 1):
        await run_single(q, i)

    print("\n" + "=" * 70)
    print("COMPLETE: Supervisor-Workers Pattern Demo Done!")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(main())
