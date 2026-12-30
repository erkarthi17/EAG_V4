# Session 1 — Project Kickoff, Foundations & the SDLC Baseline

**Author:** KK (Karthick Kannan) · Notes in own words from the session transcription · EAG V4

## Core idea

We are learning to build **agents, not raw LLMs**. A model on its own predicts text; wrapped in a harness (tools, loop, memory, guardrails) it becomes something that can do work. The human role shifts from typing code to thinking, specifying and judging — closer to a manager who sets permissions and stays in the loop for consequential decisions.

## How learning works here

- Reverse order: **why → how → what** is the goal, taught as what exists → how it works → a small slice of why.
- Knowledge ladder: data → information → knowledge → wisdom.
- Producer mindset: build in public, share weekly demos; shipped projects are the portfolio.

## Model foundations

- A model is its **weights**; training adjusts them to minimise loss using gradients, backpropagation and a learning rate.
- Text enters as **tokens** (IDs). Spaces and capitalisation change tokens; subword pieces are the working unit.
- Neural nets as universal approximators; the modern era runs Hinton → AlexNet → GPUs. Precision choices (FP32, FP16, INT8, INT4) trade accuracy against RAM.
- Self-supervised learning on raw data; one architecture across modalities.
- Transformer pieces: embeddings made contextual by **attention (Q/K/V)**, positional encoding, multi-head attention, add-and-norm (a fixed rule plus a learnable loophole — a recurring design pattern), feed-forward layers, softmax output, decoder-only generation, residual connections. "Attention Is All You Need" is the landmark paper.

## Agentic SDLC

Plan → specify → build → test → review → release → maintain, owned end to end — the Forward Deployed Engineer shape. When agents write code fast, the bottleneck moves to **review, testing and decisions**.

- Write specs for a reader with **no memory** who takes everything literally.
- Separate **specification** (what to build) from **owner rules** (non-negotiables). Keep a tracker / decision log.
- Failure modes: missing context, parallel agents colliding, self-tests agreeing with the builder's mistakes, compounding errors, scope drift.
- Remedies: independent critic agents (writer ≠ reviewer ≠ deployer), notice-board style communication between agents, versioned specs starting from an MVP, human sign-off checked against spec + owner rules.

## Tools and working rules

- Coding agents: Claude Code, Codex, Antigravity, Cursor. Context compaction loses information — expect it.
- Commit to git constantly; an agent can delete work. Markdown is the shared format.
- Four checks: fastest path, state of the art, what competitors do, tests passing and committed.
- Deterministic tests bound probabilistic models. Enterprises need their **own benchmark**. RAG and inference cost behave differently at deployment scale.
- Bubble vs capability: prompt-engineering hype ages fast; engineering judgement compounds.

## Interview models

- Spec + owner rules = the contract. Humans are the bottleneck — design around review capacity.
- Reasoning effort = thinking time you choose to pay for.
- Portfolio = shipped, demonstrable projects.

## Warehouse/FDE angle

A WMS implementation already runs this SDLC: functional spec + owner rules ("inventory accuracy is never traded away"), independent UAT separate from builders, go-live sign-off against the spec. Agentic delivery adds speed; the governance shape is familiar.

## Assignment

Chrome extension plugin plus a YouTube demo.

## Depth additions (full transcript review, 30 Dec 2026)

### Model foundations, deeper
- Gradient gives direction/relative strength, not exact distance to optimum; learning rate scales correction, overshoot risk across billions of parameters.
- Loss need not reach zero: language has multiple plausible continuations; soft targets can beat forced one-hot confidence.
- Universal approximation is existence, not delivery: says nothing about data, trainability, inference cost.
- Transformers won by removing four bottlenecks (per-modality architectures, labelled data, scaling, short context); self-supervised prediction turned raw text/images into signal.
- Everything becomes a sequence of numbers: token IDs, image patches, mel-spectrograms, frames, time-series. "Omni" = modality encoders into shared representations, not human-like understanding.
- Embeddings start static, attention makes them contextual (river vs financial "bank"); many dimensions have no human label. Embedding spaces are model-specific — in RAG, retrieved *text* goes into context, not the vector. Common trap.
- Q/K/V operationally: query·key dot products → softmax weights → weighted mixture of values. Multi-head = parallel learned projections, concatenated; heads are not pre-labelled topic compartments.
- Residuals retain earlier representation if update is unhelpful; normalisation controls activation scale. Learnable scale/shift = concrete "fixed rule plus learnable loophole".
- Softmax sensitive to logit scale: larger multiplier sharpens distribution.
- Reasoning is distributed feature activation; interpretability can expose shortcuts/bias (face-based nurse/doctor example) to fix data/inputs.
- Reasoning effort buys intermediate computation (cyclist/dog puzzle: instant 10 km vs correct 20 km) — paid tokens, not free intelligence.

### Agentic SDLC, operating details
- Instruction completeness > prompt tricks: defined terms, unambiguous objective, testable completion, know when to ask.
- Tracker needs objective acceptance test + visible state per spec item; sign off against critic evidence, not every line.
- Decision log: decision, owner, rationale, spec version — human-decided vs agent-inferred vs assumed.
- Protect spec/owner rules from implementers; agents propose, never silently edit governing rules to pass. Scope drift starts as polish.
- Smallest genuinely complete end-to-end MVP first; version spec as evidence arrives.
- CI/CD is bottleneck: tier tests (fast deterministic every change, deep suites at gates). Label-format change ≠ inventory-allocation validation burden.
- Convert review concerns (efficiency, licensing, memory, maintainability) into critic questions/benchmarks/tests. Correct code can fail owner rule on performance (instructor's tokenizer example).
- Owner rules can be implementation preferences: language, latency ceiling, CPU budget. WMS: never adjust stock without approval; use existing integration contract.
- One orchestrating/PM agent as human interface delegating to specialists; orchestrator itself needs permissions, budgets, notice board, independent verification.
- Production debugging from evidence (logs/traces/timing); seniority = domain intuition directing search.
- Planning mode is workflow choice, not guarantee; mode label ≠ permissions/stopping rules.
- Instructor estimates (attribute, not benchmarks): undisciplined agent coding saves little after review; disciplined process maybe 40–50%. Don't promise 70–80%.

### Deployment, cost, architecture
- Building with agent ≠ deploying agentic product: subsidised subscription hides inference bill; enterprise RAG at scale costs real money.
- Replacing people counts only at sustainable total cost; token budgets/routing/caps are business case.
- Traditional ML still wins some problems: surrogate models for simulation/design scan (warehouse: demand, slotting, travel-time, labour planning).
- Deterministic vs agentic by rate of change: fixed known packages → deterministic vision; continually new packaging → agentic/active learning.
- Silo deployed agents by authority: stock enquiry ≠ stock adjustment ≠ carrier booking ≠ financial approval.
- Frameworks compatible with, not substitute for, harness knowledge; graph orchestration + skills complementary.
- Many copies of one model ≠ independent minds; identical settings reproduce identical mistakes.
- Smaller/local models increase harness importance (routing, permissions, updates, observability).

### Interview Q&A / traps
- "Make LLM deterministic?" Wrong goal: model probabilistic where judgement helps; tools/tests/permissions/acceptance deterministic.
- "Probabilistic test agent validates how?" Test selection may be probabilistic; executed assertions deterministic.
- "One strong agent do everything?" Conflicting incentives/permissions; separation = independent evidence, limited blast radius.
- "Why harness if framework exists?" Debug, optimise, secure, replace framework.
- "Senior engineer differentiator?" Domain common sense agents miss; know which practice to demand and verify.
- "FDE vs SDLC architect?" FDE owns one customer system end-to-end; SDLC lead coordinates several FDEs/specs/budgets/evidence.
- One-liner: "Agents accelerate production; specifications, independent tests and decision ownership determine whether that speed becomes delivery."
