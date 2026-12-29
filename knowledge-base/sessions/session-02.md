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
