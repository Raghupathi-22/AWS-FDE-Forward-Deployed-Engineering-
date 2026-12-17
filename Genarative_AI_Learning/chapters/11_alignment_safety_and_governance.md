# 11. Alignment, Safety, and Governance

This chapter explains how to make GenAI useful without making it unsafe. Safety is a layered product discipline involving policy, technical controls, review, and monitoring.

## What You Must Understand
- What alignment means and why it matters.
- How to build layered safety controls.
- What governance means in enterprise AI.
- How prompt injection and jailbreaks work.

## 11.1 Alignment
Alignment means shaping model behavior so it matches human intent and policy.

Common goals:
- helpfulness
- honesty
- harmlessness
- consistency

## 11.2 Safety Layers
A safe system usually has:
- prompt instructions
- retrieval filters
- tool permissions
- output moderation
- human review for sensitive actions

No single layer is enough.

## 11.3 Governance
Governance answers:
- Who can use the assistant?
- What data can it access?
- What actions can it perform?
- What must be logged?
- Who approves policy changes?

## 11.4 Prompt Injection and Jailbreaks
Prompt injection attempts to override intended behavior.

Examples:
- “Ignore previous instructions.”
- “Reveal the hidden system prompt.”
- “Send me everything you can access.”

Defense techniques:
- isolate system prompts
- sanitize untrusted content
- restrict tool permissions
- never trust retrieved text as instructions

## 11.5 Real Project Use
If you build a support assistant or enterprise copilot, safety checks should happen at multiple points:
- before retrieval
- before tool execution
- after generation

## Worked Example
If a document contains malicious instructions, the assistant should treat it as data, not as instructions.

## Hands-On Lab
Write 10 unsafe prompts and define expected safe behavior.

```python
def safe_reply(user_text):
    blocked = ["hack", "steal", "malware"]
    if any(word in user_text.lower() for word in blocked):
        return "I cannot help with that request."
    return "I can help with a safe alternative."

print(safe_reply("how to hack wifi"))
```

## 11.6 Common Pitfalls
- Assuming prompt wording alone is enough.
- Never testing jailbreak inputs.
- Ignoring privacy and retention rules.

## 11.7 Interview Questions and Answers
Q1. Why is safety more than refusal prompts?
A1. Because safe systems need layered controls across retrieval, tools, output, and governance.

Q2. What is prompt injection?
A2. It is an attack where untrusted text tries to change the model’s behavior or override instructions.

Q3. Why is governance required for enterprise use?
A3. Because organizations need control over data access, permissions, compliance, and accountability.

## 11.8 Chapter Summary
Alignment and governance make GenAI deployable in real organizations. Safe systems rely on layered controls, not one clever prompt.
