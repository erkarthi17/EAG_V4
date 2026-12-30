# Session 2 — Modern LLM Internals, Model Behaviour & Structured Outputs

**Author:** KK (Karthick Kannan) · Notes in own words from the session transcription · EAG V4

## Tokenization

- Choices: characters, whole words, or **subword BPE** (byte-pair encoding merges frequent pairs). Vocabulary size is a design trade-off.
- **Fertility ratio** = tokens per word. Indic languages can cost 50–60% more tokens than English for the same meaning — cost and context impact.
- Numbers split into pieces, which hurts arithmetic. Code indentation consumes tokens too.

## Context economics

- Input context (~1M tokens at the frontier) is processed **in parallel — cheap**. Output is generated **sequentially — expensive**.
- KV cache avoids recomputing attention for past tokens. Prompt caching means resent history is cheap; compaction discards information permanently.
- Keep working context well below the maximum; ground answers in documents; split big jobs across sub-agents with separate contexts.

## Training stages

1. **Pretraining:** causal language modelling on raw text, ~95% of total compute. Result: a completion engine.
2. **SFT:** supervised fine-tuning on ~100k instruction/response pairs. Result: follows instructions.
3. **RLHF / DPO:** preference optimisation for helpfulness, safety and refusals.
- **LoRA** adapters adapt a model cheaply without full retraining.
- Scaling laws (Chinchilla) balance parameters vs data; **MoE** routers activate only a few % of parameters per token. Under- or over-training wastes compute; frontier training is a team-scale effort.

## Model landscape and weaknesses

- Reasoning effort is a dial; fast/cheap tiers for routine work; open-weight models gated by local RAM; multimodal via vision encoders (ViT/CLIP); uncensored variants exist.
- Weaknesses to design around: spelling and counting, arithmetic (delegate to code), confident mistakes, long-context forgetting, temperature-driven variance.

## Structured outputs — the bridge to agents

- **JSON is a contract** between model and code.
- **Agent = LLM + function/tool access.** The harness intercepts the model's tool call, executes it, and hides the plumbing from the model.
- **Validation loop:** define schema → parse → validate → return the error to the model → retry (max ~3) → escalate to a human.
- Never trust a provider's schema mode alone; strip markdown code fences before parsing. Weaker models failing validation more often is itself a model-selection signal.

## Practical hygiene

- Tools: tiktoken for counting, AI Studio for keys. Secrets in `.env`, **never committed** — stolen keys get abused fast.
- Stream responses; use the lowest model/effort that passes; separate research models from execution models.
- Token burn, silent model "nerfing", and privacy are operational risks. Fine-tuned ≠ agent.

## Interview models

- Pretrained = completion; SFT = usable assistant; +tools/loop = agent.
- Input cheap, output expensive — shape prompts and outputs accordingly.

## Warehouse/FDE angle

Structured output discipline mirrors EDI/API contracts between WMS, OMS and WCS: schema-validate every message, return errors to the sender, retry bounded times, escalate to a human. Never trust the sending system.

## Assignment

LLM inside the Chrome extension with JSON schema, validation and retries; compare models and report valid-JSON rate, latency and cost in a README table, plus demo.

## Depth additions (full transcript review, 30 Dec 2026)

### Tokenization / sequence modelling
- Vocabulary size trade-off: ~50k→100k→200k+ (instructor), diminishing English savings, larger candidate set scored each step. Code indentation merging was a sharp win, then flattened.
- Surface form changes identity: leading space/capital = different token ID. Normalise SKUs, location codes, carrier references before prompting.
- Frequency decides cheapness: tokenizer built pre-training from corpus stats; rare domain terms fragment. Test sovereign/Indic model claims by tokenizer representation, not benchmarks alone. Script ≠ language (transliterated Indic in Latin script works from online volume).
- Next-token is next-thing: DNA, image patches, navigation, chess. Line: transformer learns conditional sequence structure; language is richest training sequence.

### Forward pass, context, cache, cost
- Shifted prediction: N tokens → N shifted predictions in training forward pass; only final position is new at inference.
- Three prices: fresh input, cached input, output (instructor example output ~5× input). Each turn resends history as input. Max output cap ≠ context size.
- Three caches, don't conflate: KV cache (provider-internal prefix reuse), prompt caching (billing layer, short TTL ~1h in his example), memory file (permanent text harness reinserts, paid every time). Cache expiry ≠ retention/deletion — contract question.
- Compaction control limited: fork earlier or manual compaction (extract, restart fresh as system prompt). Keep stable prefix unchanged for cache hits; working limit well under advertised max.

### Training, scaling, alignment
- Scaling laws as investment tool: fit small runs, extrapolate, compare cheaply. Chinchilla ~20 tokens/param old rule; instructor claimed modern ratios far higher (attribute). Compute ≈ 6×params×tokens FLOPs.
- MoE: separate total vs active parameters (examples 7/384, 8/256 ≈3% active). Trap: quoting either as the other.
- Pretraining has no intent: base model continues question with discussion. SFT = answering intent; preference tuning = taste/refusals/locale. Q&A JSON support bot = SFT material, not pretraining — likely trap.
- RLHF: reward model from rankings, optimise against it. DPO: direct on preference pairs. Judge-generated preferences ≈ RLAIF. Guard/classifier model screening prompt is separate refusal layer.
- Distillation: student mimics teacher outputs; reasoning-effort dials taught with matched short/medium/long traces — learned behaviour paid in output tokens.

### Landscape / failure mechanisms
- Hosting is governance: third-party-hosted open-weight ≠ self-hosted privacy. RAM/unified memory gates local deployment. Abliterated variants remove refusal and protection; over-refusal blocking legitimate work is enterprise risk.
- Weakness mechanisms: spelling (token IDs hide letters), arithmetic (no lookup for novel numbers), confident errors (confident training text + compaction dropping correction). Hallucination as capability/context limit, not lying. Instructor dismissed lost-in-the-middle as outdated — attribute, verify on own benchmark.

### Structured outputs / harness / enterprise
- Tool call is structured text; each tool expands risk surface. Warehouse: read-only stock lookup and stock adjustment are different risk classes, never one permission.
- Validation beyond schema: compile, functional, "does action land right" — business rules as executable flow. Weaker model failing schema complexity is a finding to report.
- Same model, different agent = harness difference. FDE skill: decide what model controls vs must never control.
- Enterprise shape: don't train agent on codebase; let it read code, generate architecture docs, human validates. Domain agents per team/system under orchestrator, restricted data cropped out. Standardise harness for same work; different work may justify different harnesses. Transfer: WMS/OMS/WCS agents, one orchestrator, site-standard rules.

### Interview Q&A / traps
- "Used a raw LLM?" Almost certainly not; chat = fine-tuned model in harness.
- "Bigger context solves memory?" No: resent/billed, compaction discards, grounding + sub-agents win.
- "Fine-tune on documents to teach knowledge?" SFT for behaviour/format; retrieval supplies facts.
- "Same model, different performance?" Harness.
- "Prompt caching a privacy feature?" No, cost/latency with TTL; retention contractual.
- Portfolio: active project people use + variety > lines of code; MVP 1–3 must-have features, timebox, many finished variants.
