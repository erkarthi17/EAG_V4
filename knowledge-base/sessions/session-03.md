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

## Depth additions (full transcript review, 30 Dec 2026)

### Just-enough Python, why
- Not to compete with coding agents: avoid helplessness when credits/provider/code fail in production. Read code, recognise parts, freeze execution.
- `code.interact(local=locals())` live REPL at that point; Ctrl-D resumes, `exit()` ends. `pdb.set_trace()` stepping/breakpoints. Dev aids, not production observability.
- Async: independent calls concurrent, total ≈ slowest not sum; parallel tests stop CI ballooning. Sequential dependencies stay sequential.
- venv = reproducibility: pinned versions, isolated deletable project, same behaviour elsewhere. Unpinned = "works on my computer".

### Emergence, reasoning, behaviour
- Emergent = neither programmed nor directly trained (arithmetic, multitask, program synthesis after scale threshold); latent-heat phase-change analogy.
- Counter: exact-match scoring makes progress look sudden; partial credit shows smoother improvement. Interview-safe: underlying gradual, usefulness jumps at exactness threshold for code/JSON/tool calls.
- Instructor claimed emergence threshold fallen toward few-billion params (attribute). Local/open lag ~6 months (attribute, verify).
- In-context learning: examples teach naming/mapping/formatting, no weight update, temporary/context-bound.
- Manual chain-of-thought scripting increasingly obsolete with reasoning models: give problem/context/constraints/budget. Hidden reasoning = capability vs auditability.
- Test-time compute: more thinking is cost/latency dial, not automatically better.
- Quantization normally post-training inference compression; training higher precision (BF16). MoE doesn't abolish emergence: router must learn expert selection.
- Deployed model doesn't learn continuously from chats; providers train successor. Recursive self-improvement needs human alignment checking.
- Dense text as image can cost fewer tokens (patch tokenisation) — measure, not universal trick.

### What makes an agent
- Tests: perceive environment, bounded decisions, act toward goal, persistence without per-step permission.
- Environment not discovered magically: harness declares tools/documents/internet/permissions.
- Explicit exclusions (spending, deleting) with narrow exceptions; destructive capability default off.
- Raw LLM = single-response, no continuity/self-initiation. Chat products are agents around models.
- Model never executes tool: emits name+arguments; harness validates/executes/records/returns observation.
- Tool names/descriptions are control system; duplicate tools can be ranked by harness success statistics — learning in harness state, not weights.
- Instructor claimed ~14 generic tools cover most general actions + domain skills (his framework, not standard).

### RAG mechanics/traps
- Embedding: variable text → fixed-dimension vector (e.g. 768); input ceiling model-specific, output dimension fixed.
- Chunk by coherent topic first, size second. Mixed-topic page splits; coherent long doc splits only to fit model.
- Index/query same embedding model; changing = re-embed/reindex everything, expensive migration. Answering LLM can change independently.
- Flow: optional query rewrite → embed → nearest chunks → original text → synthesise or state evidence absent/outdated.
- Retrieval locates evidence; top-k may miss, nearest ≠ correct. Grounding = traceability to document/page/paragraph.
- FAISS/HNSW approximate search trades recall for speed; semantic finds conceptually related wording keyword misses.
- RAG read-oriented: finds refund policy, can't process refund. Agent may contain RAG, fall back to web, then act.
- Instructor: RAG won't disappear (private corpora can't all enter context); parametric fine-tuning poor replacement (costly, hard update). Codebase fixing: direct repo access + skills over indexing everything.

### Harness/skills/architecture
- Harness binds model/tools/RAG/memory/routing/budgets/approvals/debugging/human comms + execution environment/hardware.
- Reasoning types: deductive (necessary), inductive (generalise), abductive (most plausible — warehouse diagnosis; confidence/evidence matter).
- Working memory = live context; long-term memory is harness owner's job: decide what survives compaction in documents, don't trust summarisation.
- Tool = function. Skill = manual around tools (when/when not/order/scripts/assets/versions/routing). MCP = standard exposure; skill can exist without MCP.
- Don't expose thousands of APIs: skill description first, full manual on relevance, sub-agent gets curated top tools + lookup. Else descriptions eat context.
- Deterministic work needs no agent. Single agent: small toolset/few iterations. Multi-agent justified by complexity/duration/separation, not fashion.
- Contradictory sub-agents = harness problem: manager owns decomposition/synthesis. Fixed graph with LLM nodes still non-deterministic, subsystem not fully autonomous.
- Observability/evals separate layer: traces, token use. Instructor claimed tracing may be legally required — verify jurisdiction.
- A2A agent-to-agent, A2UI agent-generated UI; neither replaces MCP.

### Manual loop details
- System-prompt tool definitions don't execute; first reply may be only structured request.
- Each iteration resends system prompt + growing conversation; append-and-resend is loop memory.
- Strip code fences, validate shape; provider schema helps, harness validation/retry still expected.
- Temperature zero for predictable tool formatting; provider formats differ, concept same.
- Demo cap six iterations. Max iterations, token budget, definition of done are safety controls.

### Interview Q&A/traps + warehouse
- "LLM calls function?" No, proposes; harness executes.
- "Swap embedding model later?" Only reindex; budget migration.
- "RAG dead, context huge?" No: private scale, freshness, permissions, cost, traceability.
- "Skill or MCP?" Recipe vs utensils.
- "Multi-agent when?" Separation/parallelism/permissions/duration outweigh coordination.
- "Guardrails where?" Alignment shapes, prompt guides, enforceable limits in harness.
- Trap: calling every chatbot agent / retrieval autonomous. Ask perceive/decide/change.
- Warehouse: chunk SOPs by exception type not PDF page; embedding model = long-lived commitment; deterministic allocation arithmetic, RAG procedure, agent only to act; operational tool names; stock adjustments/deletions default denied; approval consequential writes; tool-success stats; trace decisions; sensitive ERP guardrails are FDE responsibility.
