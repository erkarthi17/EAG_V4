# Session 3 — Developer Foundations & Your First Agent

**Author:** KK (Karthick Kannan) · Notes in own words from the session transcription · EAG V4

## Just-enough Python

- REPL and pdb for interactive debugging; async/await for concurrent calls; try/except where **failures are data** the agent can react to.
- Dataclasses for typed state; decorators — `@mcp.tool` turns a function plus its docstring into a tool the model can call; venv for isolation.
- Goal: read and debug code confidently, not memorise syntax.

## Capability questions

- Emergent abilities: real phase transitions, or measurement artefacts of the metric chosen? Both views argued.
- Few-shot / zero-shot prompting and **in-context learning** change behaviour with no weight update.
- Quantization shrinks models; MoE scales capacity; recursive self-improvement is the long-horizon question; hidden vs explicit chain-of-thought affects cost and auditability.

## LLM vs RAG vs agent

- **LLM alone:** answers from weights. Fast, ungrounded.
- **RAG:** retrieve relevant chunks (embeddings, chunking, vector index such as FAISS) and ground the answer. Antidote to hallucination for knowledge questions.
- **Agent:** acts through tools in a loop toward a goal.
- Rule: **simplest approach that solves the problem wins.**

## Anatomy of an agent

**Agent = LLM + harness** — tools, loop, memory, guardrails, budget, router. The harness is the product; the model is a component.

- **Skill** = a recipe/manual plus the tools it needs (procedural knowledge).
- **MCP** = the standardised interface for tools (Session 4 goes deep).
- Multi-agent systems separate roles — planner, coder, reviewer, deployer — each with distinct permissions, so no single agent marks its own homework.

## Building the loop by hand

Manual loop with Gemini: system prompt → model returns **strict JSON**, either a tool call or a final answer → parser/validator checks it → harness executes → observation goes back into context → repeat until final answer or **max iterations**. Errors are fed back so the model self-corrects. Frameworks hide these mechanics; building once by hand makes framework behaviour legible.

## Pitfalls

- Unbounded loops burn money; unvalidated JSON breaks the loop; self-review misses its own errors.
- Oversized context and poor chunking degrade quality.
- Don't reach for multi-agent or RAG when a single call suffices.

## Interview models

- Harness is the product, model is a component.
- Skill = recipe; MCP = catalogue/interface.
- Loop + tools + stopping condition = agent.

## Warehouse/FDE angle

RAG over warehouse SOPs and runbooks answers "how do we handle this exception?" An agent is justified only when it must act — create tasks, re-route work, update systems — with guardrails and a budget. Knowing which one the customer needs is the FDE judgement call.

## Assignment

Agentic plugin running more than 2 iterations on a multi-step task, with demo and repo.
