# Engineering Agentic Program (EAG) V4 - Course Notes

This repository is the working record for the Engineering Agentic Program (EAG) V4. Its purpose is to translate the course into an execution guide: what the learner should understand, what work should be completed, and what evidence should be kept before moving to the next topic.

## Learning objective

The primary objective is to build the practical foundation needed to work with agentic systems: understand model behavior, inspect and process structured information, use APIs and tools, work through code and Git history, run tests, package applications, and deploy and operate reliable services.

The current course status is:

| Detail | Status |
|---|---|
| Course | EAG V4 |
| Portal | [Axiom Learning Portal](https://axiom.theschoolofai.in) |
| Instructor | Rohan Shravan |
| Instructor email | rohan@theschoolofai.in |
| Completed sessions | 11 of 19 |
| Current mastery shown by the portal | 58% |
| Next session | [Models and Agents: Tokens and Embeddings](https://axiom.theschoolofai.in/courses/cmvq80zix089b09pnbg3vcm79/sessions/eagv4ma103/lesson) |
| Cohort or course dates | Not listed in the available course pages |

## How to use this repository

For each session:

1. Review the session objective and prerequisite concepts.
2. Take concise implementation notes in the session-specific section.
3. Record commands, code decisions, evidence, and failures that are useful for later review.
4. Complete the assignment and link the resulting artifact or submission.
5. Update the progress table and the open-questions section.

Do not treat a session title as the learning outcome. A session is complete only when the learner can explain the concepts, reproduce the work, and apply it to a practical task.

## Published course path

The portal currently lists the following progression:

| Order | Session or resource | Status / objective |
|---|---|---|
| 1 | EAG V4 Syllabus | Completed; defines the course scope and rules. |
| 2 | Telegram Group Links and GMeet Live Class Link | Completed; records course communication and live-session access. |
| 3 | Pre Read: Git and Python Essentials | Completed; establishes Git and Python prerequisites. |
| 4 | SKY FALL: Developer Readiness | Completed; applies prerequisite skills in an incident-repair simulation. |
| 5 | Session 1: Project Kickoff, Foundations and SDLC | Transcript reviewed; the Chrome extension assignment is represented by OpsLens below. |
| 6 | Models and Agents | Current module; start with Tokens and Embeddings. |
| 7 onward | Remaining sessions | 8 sessions or chapter areas remain; titles should be added as the portal exposes them. |

The exact syllabus for later sessions has not been published in the course overview available here. Add titles and objectives only when they are visible in the portal rather than inferring them.

## Session 1: Project Kickoff, Foundations and SDLC

The kickoff session set the course expectation: use agents to build useful software, while people remain accountable for defining the outcome, constraints and evidence that show the work is correct.

### Session takeaways

- **Start with a clear outcome.** Describe what the application must do and how completion will be verified before spending time polishing the interface or expanding scope.
- **Make specifications testable.** Record the expected behavior and the project's owner rules—constraints such as privacy, performance, cost or technology choices—so implementation and review have a shared standard.
- **Treat development as an end-to-end lifecycle.** Plan and specify, build, test, review, release and maintain. Agent-generated code still needs independent checks and a human acceptance decision.
- **Keep decisions and progress traceable.** Use written decisions, versioned requirements and Git commits to preserve working milestones and make changes recoverable.
- **Deliver a focused MVP first.** Complete one useful end-to-end version, then evolve its specification and capabilities instead of trying to solve every future scale concern at once.
- **Demonstrate and share the result.** The assignment was to create a useful Chrome extension, verify it in the browser, record a short walkthrough and submit the video link. Use the assignment portal's deadline.

### Session 1 assignment: OpsLens

[OpsLens](./opslens/README.md) is the repository's implementation of the Chrome-extension assignment. It helps an engineer investigate selected technical error text from a webpage:

- The Chrome extension lets the user select text, review and redact it, and explicitly submit it for analysis.
- A FastAPI backend returns a schema-validated investigation with evidence, unconfirmed hypotheses, missing information and suggested diagnostic steps.
- The project includes synthetic examples, backend tests, setup instructions and a [demo script](./opslens/demo/demo-script.md).
- It does not inspect pages on its own, verify root causes, or execute remediation. The engineer remains responsible for reviewing AI output and deciding what to do.

The MVP implementation and supporting documentation are in place. The demo recording and assignment submission link are still pending. See the [requirements](./opslens/docs/requirements.md), [architecture](./opslens/docs/architecture.md) and [threat model](./opslens/docs/threat-model.md) for scope and design details.

## Key curriculum content

### Models and Agents

**Objective:** understand how model inputs and outputs are represented and how agents use models to reason and invoke tools.

Starting session:

- [Tokens and Embeddings](https://axiom.theschoolofai.in/courses/cmvq80zix089b09pnbg3vcm79/sessions/eagv4ma103/lesson)

Capture in this section as the remaining chapters become available:

- Core concepts and definitions
- Data flow through a model or agent
- Tools and external interfaces
- Practical examples or exercises
- Failure modes and how they are detected
- Artifacts, links, or submissions

### Git and Python foundations

**Objective:** use Git to inspect, preserve, and repair work, and use Python to process files and structured data.

Key capabilities:

- Read repository history, diffs, branches, and commit metadata.
- Preserve evidence before rewriting or deleting history.
- Use variables, lists, dictionaries, loops, conditions, functions, and file access in Python.
- Interpret errors and test a fix systematically.

### API and application foundations

**Objective:** understand how services communicate and how to test the code and configuration that supports them.

Key capabilities:

- Interpret HTTP requests, responses, methods, status codes, and headers.
- Read and validate JSON data.
- Understand JavaScript and Node.js modules, npm scripts, and test-driven repair.
- Build and run applications in containers.
- Use health checks and deployment safeguards.

## Current study plan

| Priority | Action | Completion criterion |
|---|---|---|
| 1 | Complete Models and Agents, starting with Tokens and Embeddings | Session chapter is complete and concepts can be explained or demonstrated. |
| 2 | Add each later session as a dated section | The portal title and objective are recorded before implementation work begins. |
| 3 | Build a personal reference for models, agents, tools, APIs, and deployment | Notes include definitions, examples, commands, failure modes, and links. |
| 4 | Review weak areas after quizzes or submissions | Feedback and follow-up actions are recorded. |