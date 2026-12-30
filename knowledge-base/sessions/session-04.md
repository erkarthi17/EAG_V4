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
