# 14. Agents and Frameworks

This chapter explains agentic systems: LLMs that plan, call tools, remember context, and iteratively work toward a goal. Agents are powerful, but they should be used only when the task really needs planning and multi-step action.

## What You Must Understand
- What makes a system an agent.
- How agent loops work.
- Why memory, state, and tool use matter.
- When to use frameworks and when not to.

## 14.1 What an Agent Is
An agent is not just a chatbot. It is a system that can:
- interpret a goal
- choose actions
- use tools
- observe results
- decide the next step

## 14.2 Agent Loop
Typical loop:
1. Understand the task
2. Plan the next action
3. Call a tool
4. Read tool output
5. Continue or stop

This repeats until the goal is done or the system stops for safety.

## 14.3 Memory and State
Agents often need:
- short-term memory for the current conversation
- long-term memory for user preferences
- external memory for documents, notes, or task state

## 14.4 Frameworks
Frameworks such as LangChain, LangGraph, LlamaIndex, and Semantic Kernel help with:
- tool integration
- routing
- state graphs
- memory handling
- retries and observability

## 14.5 Human-in-the-Loop
Use human approval when the agent:
- sends emails
- changes data
- triggers payments
- deletes or archives records

## 14.6 How to Use in Real Projects
Agents are useful for:
- research assistants
- code assistants
- support triage
- workflow automation
- content collection and summarization

Use an agent only when a single prompt is not enough.

## Worked Example
Research assistant flow:
- search documents
- summarize findings
- save notes
- ask human to approve final response

## Hands-On Lab
Build a simple agent that follows these steps:

```python
steps = ["understand task", "choose tool", "run tool", "return answer"]
for step in steps:
    print(step)
```

Then add:
- retry logic
- timeout
- a stop condition

## 14.7 Common Pitfalls
- Letting agents act without limits.
- No traceability of tool calls.
- Using agents for tasks that are really just simple workflows.

## 14.8 Interview Questions and Answers
Q1. What is the difference between a chatbot and an agent?
A1. A chatbot mainly responds to messages; an agent can plan, call tools, and iteratively work toward a goal.

Q2. Why do agents need memory?
A2. Memory helps them retain context, user preferences, and task state across steps.

Q3. When should a human intervene?
A3. When the agent is about to take a sensitive or irreversible action.

## 14.9 Chapter Summary
Agents are useful when the task requires planning and tool use, but they need strict boundaries, state management, and oversight.
