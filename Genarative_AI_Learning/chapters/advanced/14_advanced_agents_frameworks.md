# Chapter 14 Advanced Guide: Agent Architectures and Frameworks

## Why This Chapter Matters
Agents are useful for multi-step tasks where planning and tool orchestration are required.

## Agent Architecture Patterns
- ReAct loop.
- Planner-executor split.
- Critic/refiner loops.
- Multi-agent delegation.

## Runtime Controls
- Max steps.
- Tool whitelisting.
- Timeout and retry policy.
- Human approval gates.

## Real-Time Project Usage
Project: Research assistant with verification.

Flow:
1. Plan research tasks.
2. Call search tool.
3. Validate sources.
4. Summarize findings.
5. Ask human approval for final report.

## Code Pattern
```python
def next_action(state: dict) -> str:
    if state.get("have_sources"):
        return "summarize"
    return "search"
```

## Failure Modes
- Infinite loops without stop criteria.
- Tool misuse due to weak permissions.
- Hidden state causing non-reproducible behavior.

## Interview Q&A
Q1: When should you use an agent instead of a chain?
A1: When dynamic planning and iterative tool use are required.

Q2: Why add human-in-the-loop?
A2: To control high-risk or irreversible actions.

Q3: What is key metric for agents?
A3: Task success rate with bounded cost and latency.
