# Session 4 — MCP & Enterprise Integrations

**Author:** KK (Karthick Kannan) · Notes in own words from the session transcription · EAG V4

## What MCP is

**Model Context Protocol** is a standard language between agents and tools — "USB-C for tools". Tools live **outside** the agent, are maintained by their owners, and can be reused by any host application. That ownership boundary is what makes it enterprise-shaped.

## Protocol shape

- JSON-RPC 2.0 underneath. Roles: **host** (the app), **client** (per-server connection), **server** (exposes capabilities).
- Primitives: **tools** (actions the model can invoke), **resources** (data it can read), **prompts** (reusable templates).
- `@mcp.tool` / `@mcp.resource` decorators; the **docstring is the interface** — it is what the model reads to decide whether and how to call.
- Test servers in isolation with the Inspector. Discovery flow: `list_tools` → model selects → call → result returns into context.

## Errors

- **Tool errors** (`isError`) are shown to the model so it can correct and retry.
- **Protocol errors** are programmer bugs — fix the code, don't ask the model.
- Write LLM-friendly error messages (what failed, what to try instead). Contract-test servers so consumers don't break silently.

## Transports and auth

- **stdio** for local servers; **streamable HTTP** for remote; SSE transport is obsolete; the direction is stateless.
- Remote servers use **OAuth 2.1**.
- Ticketing example: caller identity is not the API token. The LLM never sees credentials — the harness/server holds secrets and acts on the caller's behalf.

## Safety rules

- Human approval for consequential actions is enforced **in the harness, never in the prompt**. Prompt-only safety is not safety.
- Separate read tools from write tools. Retry reads freely; never blind-retry writes — design for **idempotency**.

## Token economics

- Hundreds of tools flood the context window: an example of 124 tools costing ~23k tokens dropped to ~1.5k with **deferred/progressive loading** — `search_tools` plus a generic call, fetching schemas only when needed.
- Optimise **total tokens**, not number of calls. UI protocols let servers return interfaces, not just data.

## Pitfalls

- Credentials leaking into prompts/context; write actions with no approval; vague tool descriptions causing wrong-tool selection; unversioned servers breaking consumers; loading every tool upfront destroying context.

## Interview models

- MCP = USB-C for tools. Approvals in the harness, secrets in the server, decisions in the model.
- Tool error → model fixes it. Protocol error → programmer fixes it.
- Progressive discovery is context engineering.

## Warehouse/FDE angle

Each enterprise system — WMS, OMS, WCS, carrier, ERP — exposes an MCP server owned by its team. The agent orchestrates across them; credentials stay server-side; stock adjustments and other consequential writes require human approval in the harness; read/write separation and idempotency protect inventory truth.

## Assignment

MCP server combining internet access, CRUD, local tools and a UI; one prompt exercising all three; read-only refusal on writes; at least 3 contract tests; demo plus repo.

## My mental model (Karthick, 30 Dec 2026)

```
User
  -> Agent + MCP Client (Harness Engineering)
       No tools should be written in the agent file;
       user-level control is defined here
     -> LLM (OpenAI, Gemini, etc.)
          -> MCP Server
               List of tools and their attributes/descriptions;
               alternate suggestions if MCP server <-> app interaction fails
               -> Application
```

MCP is about defining the right tools with the right descriptions, based on which the LLM takes the call via the agent.

Refinements:
- Agent/harness owns loop, permissions, approvals, iteration limits; tool implementations live in MCP servers, not the agent file.
- LLM selects tool + arguments from advertised names/descriptions/schemas; MCP server executes against the application. Tool descriptions are the interface.
- MCP primitives: Tools (model-invoked actions), Resources (app-exposed data/context), Prompts (reusable templates).
- Failures: structured, LLM-friendly errors the model can reason about; idempotent writes; read/write separation; credentials held by harness/server, never exposed to LLM; harness enforces approval before consequential calls.
- Transport: stdio local, streamable HTTP remote, JSON-RPC underneath, OAuth 2.1 for remote auth.

Interview one-liner: "MCP separates the agent harness from tool implementation: the server advertises well-described tools/resources/prompts, the LLM selects, the client/harness enforces permissions and approvals, and the server executes against the application."

## Depth additions (full transcript review, 30 Dec 2026)

### Why MCP exists: N×M problem
- Before: bespoke connector per agent×application, every app change broke connectors, integration middlemen industry. MCP: owner publishes one server, agent carries one client, shared protocol. Instructor traced Anthropic Nov 2024 open standard, later Linux Foundation — adoption because nobody owns commercially (attribute).
- MCP has no intelligence, no central host; not router/gateway/aggregator product. Shared language; LLM proposes, harness executes. Trap: middleware product vs protocol.
- One client ↔ one server; one server ↔ many clients. Host runs several clients (own URL/token/context each); identical tool names across servers don't clash — client is namespace.

### When MCP not needed
- Trigger is tool count + external ownership, not agent count. One local function: agent file. Internal standardised API one team: adds nothing. Earns place when tools multiply/cross boundaries/maintained by others.
- No provider MCP but API exists: wrap API in own server (instructor: minutes, decorator one line).
- Works without LLM: deterministic UI calls tools directly, loses model selection, hardcoded logic.

### Neighbouring protocols
- MCP vs A2A: agent→application vs agent→agent. Routing via vendor agent adds cost.
- MCP vs REST/OpenAPI: not backend replacement; REST stays behind server, MCP agent-facing layer, consumers don't read vendor docs.
- MCP vs gRPC: same RPC idea, different constraint; robotics sub-ms gRPC, agent calls tolerate JSON.
- Granularity split by product/domain, not mega-server.

### Call flow
- LLM never speaks MCP: emits tool name+arguments; harness converts to client call, JSON-RPC, server runs function, result back. Swap server changes capabilities, agent untouched; thin adapter between providers, both JSON schema.
- Connect → list_tools (names/descriptions/schemas) → select → call with id matching reply → result/error into context. Runtime discovery surfaces provider changes/deprecations immediately.
- Selective exposure is security: only decorated functions tools; internal helpers invisible. Never expose function whose existence helps attacker.
- Resources need URI (e.g. policy://refund), fixed shareable artefacts; tools compute/act. Prompt templates rarely used.
- Pass results un-sugarcoated; harness paraphrasing introduces errors. Limiting which data caller reaches is authorisation, not editing.

### Transports / stateless shift
- stdio: child process local, one client, no login, JSON line each way. Streamable HTTP: elsewhere, many clients, token every request, long/streaming. Harness chooses by server location; LLM knows nothing transports/tokens.
- Instructor stressed July 2026 revision ("MCP 2.4") breaking pre-revision examples — attribute, verify versions before quoting. Old initialize handshake session pinned to one replica behind load balancer; new stateless any replica any request.
- Design consequence: no conversational state in server memory; persist in application/database or agent context.

### Two tokens, three enforcement points
- Caller token: who/role/scopes, harness attaches from logged-in user. API token: server to backend. Same harness different role different token — accountant vs storekeeper different data identical agent.
- Recite: permissions server, approval harness, secrets server. Hardcoded tokens demo shortcut; production OAuth 2.1. No token 401; valid insufficient scope permission denied.
- Approval need not real-time: notify, queue, approve later, execute.

### Error handling: four architect cases
Coding agent skips unless told — naming them is FDE move:
1. Schema mismatch → return allowed values, model self-corrects.
2. Entity not found → say so + point to discovery tool (list, retry real id). Bare 404 teaches nothing.
3. Permission denied → explicitly do not retry, tell user. Else models loop.
4. System down → reads may retry (demo three); writes confirm not happened before retry — money-transfer rule check balance before paying again.
Gate order demo: approval → token → schema → permission → backend.

### Contract tests practice
- Consumer-written, third-party too, providers change without notice. Schedule + version/identity change; instructor: halt app rather than silently broken integration.
- Assertions: names/schemas unchanged; read-only marked and genuinely can't write; create-then-read-back; missing entity helpful guidance; invalid enum refused; write attempted exactly once; no token leaks error text. Maps rename/optional field/dropped permission/shortened error.
- Deprecated tool: shim replacement, override error guidance, or write own; customer never sees raw failure.

### Deferred loading deeper
- Architect principle, not MCP feature: harness catalogue, model sees search + generic call, schema only matches. Definitions resent every loop step, upfront taxes every turn.
- Don't bother handful tools; search overhead pays as catalogue grows.
- Search quality = names/descriptions. Fix order cost: synonyms/keywords, keyword dictionaries, semantic embedding search, small router model. Each costs more than tokens saved potentially.

### UI/operations
- Prefab UI (instructor compared A2UI) adjacent not part MCP: declarative components chart/slider/approval card, host renders, not HTML.
- Removes integration toil not operations: autoscaling/rate limits/downtime provider problem; can't guarantee third-party uptime.

### Interview Q&A/traps + warehouse
- "MCP server install middle?" No protocol; servers owners, clients host.
- "MCP or A2A?" Application vs agent. "MCP or REST?" Agent-facing standard front, REST behind.
- "Who picks tool?" LLM names/descriptions/schemas. "Safety?" Harness approval + server permissions, never prompt.
- "Why stateless?" Sessions pin replica; stateless scales horizontally.
- "Provider renamed tool overnight?" Runtime discovery new list; contract tests catch; shim/adapt.
- Warehouse line: one MCP server per system record WMS/OMS/WCS/carrier owned each team, read/write separated, stock adjustments harness approval idempotent writes, contract tests every server vendor upgrade can't silently break inventory truth.

## Architecture: agent run with MCP tools (Karthick's flow, 30 Dec 2026)

Yes — represent this as a sequence/architecture diagram; it is the clearest interview explanation of MCP.

```
User (plain English)
  |
  v
Agent + MCP Client  (harness: loop, permissions, approvals, user control)
  |  1. On startup/connect: MCP client asks MCP server "list tools"
  |     Server returns tool names, descriptions, input schemas
  v
LLM (Gemini / OpenAI / any model)
     2. Agent sends user question + tool list to LLM
     3. LLM decides: for this question, execute THIS tool with THESE arguments
  |
  v
Agent + MCP Client
     4. Harness checks permission/approval (write? consequential?)
     5. MCP client requests MCP server: execute tool X
  |
  v
MCP Server  (tool implementations live here, not in agent file)
     6. Executes tool against Application (DB/API/WMS):
        retrieve rows, update table, call service, etc.
     7. Application result/error returns to MCP server
  |
  v
Agent
     8. Passes tool output back to LLM: "you asked for X, here is result"
  |
  v
LLM
     9. Validates/interprets output; either requests another tool (loop to 3)
        or composes final answer in plain English
  |
  v
Agent -> User (plain English response)
```

Key interview points:
- Tool discovery happens first (client lists tools from server), before LLM decision.
- LLM never executes anything and never speaks MCP directly; it only selects tool + arguments. Harness/client speaks MCP; server executes.
- Loop repeats: tool result goes back to LLM, which may call more tools before final answer. Agent harness enforces iteration limits and approvals each turn.
- Errors return as structured tool results so LLM can retry, pick alternate tool, or ask user.
- Warehouse example: user asks "why is order 123 stuck?" -> LLM picks get_order_status -> MCP server queries WMS -> result back -> LLM picks get_inventory_exception -> ... -> plain-English root cause, with approval required before any stock adjustment write.

## MCP contract tests — the default nine (Karthick, 30 Dec 2026)

As an FDE, it's our responsibility to write the contracts for any MCP server we will be using. We don't own the server, so we own the contract that proves it behaves safely in our harness. These nine must pass as part of the contract test script execution/outcome:

1. **Tool names and fields stay the same** — schema stability; a rename/removal is a breaking change and must fail loudly, not silently at runtime.
2. **Only read tools are marked read-only** — annotations must match reality; a "read" tool that mutates is a trust breach.
3. **New information can be read back** — write-then-read consistency; a 200 OK alone proves nothing.
4. **Missing information gives useful advice** — structured error: what's missing, valid options, next step, so the LLM can self-correct instead of guessing.
5. **A bad status is refused** — invalid enum/state rejected server-side, never silently coerced to a default.
6. **Read access never allows a write** — least privilege enforced at the server, not just hidden in the UI/harness.
7. **A read survives two failures** — reads are idempotent and safe to retry with backoff.
8. **A write is tried only once** — writes are not blindly retried; idempotency key or no retry, to avoid duplicates.
9. **The API token never leaks** — not in tool output, errors, logs or LLM context; secrets stay harness/server-side.

Optional additions for a complete set:
10. Approval required before any destructive/consequential write (harness gate).
11. Audit trace for every call (who, tool, arguments hash, result).

Interview line: "I don't trust an MCP server because it lists tools — I trust it because my contract tests prove stability, read/write separation, structured errors, safe retries and secret hygiene on every vendor upgrade."

## Deferred tool loading / progressive discovery (Karthick's framing, 30 Dec 2026)

An MCP server can have a large number of tools based on its configuration. If the agent passes User Query + complete list of all tools retrieved from the MCP server on every turn, input tokens are very high, which increases cost. As an FDE / Agentic AI Engineer it's our responsibility to:

1. Fetch all tools available in the MCP server once and keep them in the agent-side cache/registry (harness, not LLM context).
2. Expose only a lightweight index to the LLM first — tool names + one-line descriptions, or a `search_tools` meta-tool — not full JSON schemas.
3. Based on the LLM's request/selection, retrieve only that particular tool's full schema and pass it back to the LLM with the user query.
4. LLM then calls the tool with arguments; harness enforces permissions/approvals as usual.

Result: fewer input tokens (schemas are the bulk), lower processing cost and latency, more context left for actual work, and usually better tool-selection accuracy because there is less noise.

Trade-offs: extra round-trip to load a tool; cache invalidation when server tools change (re-list on reconnect / version check); discovery quality depends on good tool descriptions — a badly described tool is never found.

Interview one-liner: "Progressive discovery: cache the full tool registry in the harness, expose a searchable index to the LLM, load full schemas only for selected tools."
