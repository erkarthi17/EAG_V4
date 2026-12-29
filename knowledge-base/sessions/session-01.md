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
