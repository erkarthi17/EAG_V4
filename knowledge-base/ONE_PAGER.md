# EAG V4 One-Pager — Interview Prep (Sessions 1–4)

**Author:** KK (Karthick Kannan) · **Last updated:** 30 December 2026 · Read in ~10 minutes.
Fuller notes: [`sessions/`](sessions/) · Process: [`README.md`](README.md)

## The cross-session spine

**Arc:** S1 why + SDLC → S2 models + structured, callable outputs → S3 build the agent loop → S4 MCP for enterprise integration.

Five ideas repeat in every session — say these first in any interview:

1. **Spec + owner rules = the contract.** Write for a reader with no memory; owner rules are the non-negotiables no spec change can break.
2. **Independent verification.** Writer ≠ reviewer ≠ deployer. Self-tests agree with their own mistakes.
3. **Token / context economics.** Input is cheap and parallel; output is sequential and expensive. Context is a budget, not a bucket.
4. **The harness is the product; the model is a component.** Tools, loop, memory, guardrails, budget and routing are where engineering lives.
5. **Ship a public demo weekly.** Producer mindset: shipped projects beat certificates.

**Warehouse/FDE translation:** a WMS go-live is the same shape — spec (functional design) + owner rules (never lose inventory accuracy), independent UAT ≠ builder, integration budget, harness = the surrounding SAP/OMS/WCS landscape, weekly demonstrable progress for the customer.

## Session 1 — Foundations & SDLC baseline

- We build **agents, not raw LLMs**: a model wrapped in a harness. The human job shifts to thinking, specifying and judging — like a manager: permissions + human-in-the-loop.
- Learn in reverse: **why → how → what** is taught as what exists → how it works → a small slice of why. Data → information → knowledge → wisdom.
- Model = weights. Training = minimise loss via gradient descent / backpropagation / learning rate. Tokens are IDs; spaces and case matter; subwords are the unit.
- Transformer essentials: embeddings made contextual by attention (Q/K/V), positional encoding, multi-head attention, add-and-norm, feed-forward layers, softmax, decoder-only generation, residual connections. Precision (FP32→FP16→INT8→INT4) trades accuracy for RAM.
- **Agentic SDLC:** plan → specify → build → test → review → release → maintain, owned end-to-end (the FDE shape). Bottleneck moves to review, testing and decisions.
- Failure modes: missing context, parallel agents colliding, self-tests confirming mistakes, compounding errors, scope drift.
- Remedies: independent critic agents, notice-board communication between agents, spec versioning (MVP first), human sign-off against spec + owner rules.
- Working rules: commit constantly (an agent can delete), Markdown as the lingua franca, deterministic tests bound probabilistic models, own benchmark for enterprise, mind RAG/cost at deployment scale. Context compaction loses information — plan for it.
- *Warehouse angle:* spec + owner rules is exactly a WMS functional spec plus "inventory truth is never negotiable"; independent UAT is writer ≠ reviewer.

## Session 2 — LLM internals, behaviour & structured outputs

- **Tokenization:** characters vs words vs subword BPE merges. Vocabulary size, fertility ratio (tokens/word), Indic languages costing 50–60% more tokens, numbers splitting hurts arithmetic, code indentation burns tokens.
- **Context:** ~1M input tokens, processed in parallel (cheap); output generated sequentially (expensive). KV cache, prompt caching (history resent but cached), compaction discards — keep working context well below the max, ground in documents, split work across sub-agents.
- **Training stages:** pretraining (causal LM, ~95% of compute, completion only) → SFT (~100k instruction Q&A) → RLHF/DPO (preference, safety, refusals). LoRA adapters for cheap adaptation. Scaling laws (Chinchilla), MoE routers activating a few % of parameters. Under/over-training wastes compute.
- **Landscape:** reasoning effort as a dial, fast/cheap tiers, open-weight models gated by local RAM, multimodal (ViT/CLIP). Weaknesses: spelling/counting, arithmetic (use code), confident mistakes, long-context forgetting, temperature variance.
- **Structured output = JSON contract.** Agent = LLM + function/tool access; the harness intercepts calls, executes, hides plumbing.
- **Validation loop:** schema → parse → validate → send error back → retry (max ~3) → human. Never trust provider schema alone; strip code fences; weaker models failing more is a model-selection signal.
- Hygiene: API keys in `.env`, never committed; streaming; lowest model/effort that works; separate research vs execution models. Fine-tuned ≠ agent.
- *Warehouse angle:* structured output is the EDI/API contract discipline — schema-validate every WMS↔WCS message, retry with the error, escalate to a human; never trust the sender.

## Session 3 — Developer foundations & first agent

- Just-enough Python: REPL/pdb, async/await, try/except treating failures as data, dataclasses for typed state, decorators (`@mcp.tool` — the docstring becomes the tool description), venv. Read/debug code; don't memorise.
- Emergent abilities: possibly a measurement artefact; phase-transition analogy. Few/zero-shot and in-context learning need no weight update. Quantization, MoE, recursive self-improvement, hidden vs explicit chain-of-thought.
- **LLM vs RAG vs agent:** weights alone vs retrieved grounding (embeddings, chunking, FAISS) vs acting through tools in a loop. Use the simplest that solves it; grounding is the antidote to hallucination.
- **Agent = LLM + harness:** tools, loop, memory, guardrails, budget, router. **Skill = recipe/manual + tools** (procedural knowledge). **MCP = standardised tool interface.**
- Multi-agent separation: planner / coder / reviewer / deployer with distinct permissions.
- Build the manual loop once: system prompt, strict JSON (tool call *or* final answer), parser/validator, execution, observations back in, max iterations, errors self-correct. Frameworks hide these mechanics — know them first.
- Pitfalls: unbounded loops burn money, unvalidated JSON breaks, self-review misses, oversized context/chunks, reaching for multi-agent/RAG when one call suffices.
- *Warehouse angle:* RAG over SOPs/runbooks for exception handling; an agent only when it must *act* (re-slot, re-route, raise tasks) — otherwise a grounded answer is cheaper and safer.

## Session 4 — MCP & enterprise integrations

- **MCP = standard language between agents and tools** ("USB-C for tools"). Tools live outside the agent, maintained by their owners, reusable by any host.
- Protocol: JSON-RPC 2.0; **host / client / server**. Primitives: **tools** (actions), **resources** (data), **prompts** (templates). `@mcp.tool` / `@mcp.resource` — the docstring *is* the interface the model uses to decide. Test servers in isolation with Inspector; discovery via `list_tools`, then select → call → result into context.
- **Errors:** tool errors (`isError`) are visible to the model so it can fix and retry; protocol errors are programmer bugs. Write LLM-friendly error messages; contract-test servers.
- **Transports:** stdio for local, streamable HTTP for remote; SSE is obsolete; direction is stateless. OAuth 2.1 for remote servers.
- **Security:** caller identity ≠ API token; the LLM never sees credentials — harness/server holds secrets. Human approval for consequential actions lives in the harness, never in the prompt. Separate read vs write tools; retry reads freely, never blind-retry writes (idempotency).
- **Token economics:** hundreds of tools flood context (124 tools ≈ 23k tokens → ~1.5k with deferred/progressive loading: `search_tools` + generic call, schemas fetched when needed). Optimise total tokens, not call count. UI protocols let servers return interfaces.
- *Warehouse angle:* WMS, OMS, WCS and carrier APIs as MCP servers owned by each system team; agent orchestrates, credentials stay server-side, stock-adjustment writes need human approval in the harness.

## Interview mental models — one-line answers

- "What's an agent?" — *An LLM in a harness: tools, loop, memory, guardrails, budget — with a stopping condition.*
- "Pretrained vs SFT vs agent?" — *Pretrained completes, SFT follows instructions, +tools and a loop makes it an agent.*
- "RAG or agent?" — *RAG grounds answers; an agent acts. Use the simplest that solves the problem.*
- "Skill vs MCP?" — *A skill is the recipe; MCP is the standardised catalogue of tools it can call.*
- "Why structured output?" — *JSON is a contract: schema, parse, validate, error back, retry, then human.*
- "Input vs output cost?" — *Input is parallel and cheap; output is sequential and expensive — design accordingly.*
- "How do you stop agents going wrong?" — *Spec + owner rules, independent verification, deterministic tests, human sign-off on consequential actions.*
- "MCP in one line?" — *USB-C for tools: one standard interface, owners maintain servers, any host can connect.*
- "Tool error vs protocol error?" — *Tool errors go back to the model to fix; protocol errors are bugs for the programmer.*
- "Where do secrets and approvals live?" — *Secrets in the server, approvals in the harness, decisions in the model — never credentials or safety in the prompt.*
- "Reasoning effort?" — *Thinking time is a dial you pay for; use the lowest setting that passes your benchmark.*

## Pitfalls to name before they trap you

- Prompt-only safety is not safety. Credentials in prompts/context leak.
- Write actions without approval or idempotency are irreversible mistakes waiting to happen.
- Vague tool descriptions → wrong tool chosen. Unversioned servers break consumers.
- Loading every tool upfront destroys context; self-review and self-tests confirm their own errors.
- Context compaction silently loses information; long context still forgets.
- Fine-tuned ≠ agent; bigger context ≠ better; multi-agent ≠ better than one good loop.
- Keys committed to git get stolen; unbounded loops burn budget; arithmetic/spelling/counting need code, not vibes.

## My FDE angle (say it plainly)

11 years of warehouse/supply-chain systems (Blue Yonder WMS/Dispatcher, SAP/OMS/WCS integration) is the domain; EAG V4 is the agentic engineering layer on top. The pattern transfers directly: spec + owner rules, independent UAT, integration contracts, human approval on stock/financial writes, cost-aware design at operational scale. Build it, use it, evolve it — with a human feedback loop and a measurable outcome.

## Depth layer (full transcript review, 30 Dec 2026)

- **S1:** Gradient = direction not distance; loss need not hit zero; universal approximation ≠ delivery; embeddings model-specific (RAG puts retrieved text, not vector, in context); residuals retain, normalisation controls scale; decision log (owner/rationale/spec version); protect spec from implementers; tier CI tests by blast radius; silo agents by authority; traditional ML surrogates still win structured problems; deterministic vs agentic by rate of change.
- **S2:** Surface form = token identity (normalise SKUs/codes); three prices (fresh/cached/output) and three caches (KV/prompt/memory file) — cache expiry ≠ retention; scaling laws as investment tool; MoE total ≠ active params; pretraining no intent, SFT answering, preference taste — Q&A JSON is SFT not pretraining; RLHF reward model vs DPO direct pairs vs RLAIF judges; same model different agent = harness; domain agents + orchestrator, standardise harness for same work.
- **S3:** Agent tests perceive/decide/act/persist; model proposes, harness executes; RAG chunk by topic, embedding model change = full reindex, nearest ≠ correct, RAG reads agent acts; skill manual vs MCP exposure; multi-agent only when separation outweighs coordination; loop resends growing context, temperature zero, iteration/budget/done are safety controls.
- **S4:** MCP kills N×M connectors, is protocol not middleware, no central host; one client↔one server namespaces tool names; not needed for one local function; MCP application vs A2A agent, REST stays behind; LLM never speaks MCP; selective exposure is security; stateless design (no server-memory state, instructor's 2026 revision claim — verify); caller token vs API token; four error cases (schema→allowed values, not found→discovery tool, permission→do not retry, down→confirm write didn't happen); consumer contract tests incl. no token leak; deferred loading is architect principle not MCP feature.
- **Extra one-liners:** "Agents accelerate production; spec, independent tests and decision ownership make it delivery." · "Cache is cost, retention is contract." · "Skill is recipe, MCP is utensils, harness is kitchen rules." · "Permissions server, approval harness, secrets server."
