# EAG V4 Knowledge Base

**Author:** KK (Karthick Kannan) · **Last updated:** 29 December 2026 · **Sessions covered:** 1–4

One common source of truth for what EAG V4 actually teaches — distilled from each session's transcription into interview-ready knowledge, not a transcript dump.

## Why this exists

- **Interview preparation:** one dense [ONE_PAGER.md](ONE_PAGER.md) readable in ~10 minutes before an FDE / agentic-AI interview.
- **Proof of learning:** shows concepts understood and applied, session by session, alongside the shipped projects in this repo.
- **Compounding:** every future session appends here, so the knowledge base grows with the course instead of scattering across notes.

## How to use it for interview prep

1. Read [ONE_PAGER.md](ONE_PAGER.md) end to end — cross-session spine first, then per-session concepts.
2. Practise the **one-line answers** out loud. If you can't say it in one line, you don't own it yet.
3. For any concept you stumble on, open the matching session note in [`sessions/`](sessions/) for the fuller picture.
4. Map each concept to a warehouse / enterprise example (the one-pager does this) — FDE interviews reward customer-problem → prototype → outcome stories, not definitions.
5. Revisit the **pitfalls** section last; most interview traps live there.

## Index

| Session | Topic | Notes |
|---|---|---|
| 1 | Project Kickoff, Foundations & the SDLC Baseline | [session-01.md](sessions/session-01.md) |
| 2 | Modern LLM Internals, Model Behaviour & Structured Outputs | [session-02.md](sessions/session-02.md) |
| 3 | Developer Foundations & Your First Agent | [session-03.md](sessions/session-03.md) |
| 4 | MCP & Enterprise Integrations | [session-04.md](sessions/session-04.md) |

Start here: **[ONE_PAGER.md](ONE_PAGER.md)**

## How future sessions get appended

After each new EAG V4 session:

1. Read the full session transcription.
2. Write `sessions/session-NN.md` in own words — key concepts, mental models, pitfalls, assignment. No verbatim transcript reproduction.
3. Append the session's key concepts to `ONE_PAGER.md` (per-session section + any new one-line answers / pitfalls), keeping it ~10-minute readable — merge or prune rather than only growing.
4. Update the index table above, the sessions-covered line, and the last-updated date.
5. Commit with message: `docs(knowledge-base): add EAG V4 Session N to one-pager interview prep by KK`

## Principles

- Own words only; short phrases, no copied transcript.
- Every concept should survive the question: *"How would you use this for a customer?"*
- Honest scope: coursework/prototype knowledge is labelled as such, never dressed as production experience.
