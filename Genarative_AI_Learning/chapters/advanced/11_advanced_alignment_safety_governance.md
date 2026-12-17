# Chapter 11 Advanced Guide: Alignment, Security, and Governance

## Why This Chapter Matters
Unsafe GenAI systems fail in production regardless of raw model quality.

## Security Threat Model
- Prompt injection.
- Data exfiltration.
- Tool abuse.
- Jailbreak attempts.
- Sensitive output leakage.

## Layered Safety Architecture
1. Input classification.
2. Prompt-level policy controls.
3. Retrieval content sanitization.
4. Tool permission guardrails.
5. Output moderation and PII redaction.
6. Human escalation for high-risk tasks.

## Real-Time Project Usage
Project: Financial assistant.

Must have:
- strict refusal rules
- action confirmation workflow
- full audit trail

## Code Pattern
```python
def redact_pii(text: str) -> str:
    return text.replace("@", "[at]")

print(redact_pii("user@example.com"))
```

## Failure Modes
- Relying only on system prompt for safety.
- No adversarial testing suite.
- Missing access controls for tools.

## Interview Q&A
Q1: Why are layered controls necessary?
A1: Single-layer defenses are bypassable; layered architecture reduces exploit success.

Q2: What is prompt injection risk?
A2: Untrusted input manipulating model behavior or leaking protected instructions/data.

Q3: What is governance in GenAI?
A3: Policies and controls for access, compliance, accountability, and lifecycle management.
