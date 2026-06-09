# Lab Assignment: Supervisor-Workers Pattern

**Sinh viên:** Trần Văn Huy  
**Mã số:** 2A202600712

## Cải tiến từ Day08

Thay vì single agent đơn giản, hệ thống sử dụng **Supervisor-Workers pattern** với:
- **Supervisor Agent**: Phân tích câu hỏi, routing thông minh, tổng hợp kết quả
- **Legal Worker**: Chuyên về luật hợp đồng, dân sự
- **Tax Worker**: Chuyên về luật thuế
- **Compliance Worker**: Chuyên về regulatory compliance

## Kiến trúc

```
User Question
  → Supervisor: phân tích & routing
    → [Legal Worker] ─┐
    → [Tax Worker]    ├─ SONG SONG (Send API)
    → [Compliance]   ─┘
  → Supervisor: tổng hợp kết quả
  → Final Answer
```

## Chạy

```bash
cd legal_multiagent
uv sync
cp .env.example .env
# Thêm OPENROUTER_API_KEY
uv run python -m Lab_Assignment.main
```
