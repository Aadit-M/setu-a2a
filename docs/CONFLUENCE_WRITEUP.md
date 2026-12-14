# Setu: a governed hub for agent-to-agent work

*Project write-up for understanding. Covers what Setu is, how it works end to end, what it is good for, and where it stops. Setup and installation are out of scope (see the README).*

**Status:** MVP complete. Every phase of the build spec is built, plus the facade persistence, signed results, push notifications, teams, analytics and a redesigned web app. Three demos run end to end.

---

## 1. Summary

Organizations are ending up with many AI agents, each built by a different team: a valuation agent in Finance, a contract-review agent in Legal, a KYC screener in Compliance. Each works on its own. Setu connects them.

Setu is an **A2A hub**. A team registers its existing agent by pasting its Agent Card URL. Agents then collaborate across departments in shared **rooms**. Every cross-department step is:

- **Checked against policy** (is this department pair allowed to talk, and about this topic?)
- **Checked against delegation** (did a named human grant this agent the authority to ask?)
- **Traced** (one trace ID follows the request across every hop)
- **Audited** (every decision is written to a tamper-evident, hash-chained log)
- **Optionally gated** (a sensitive step pauses until a person in the right department approves)

Routing is deterministic. No LLM decides who talks to whom. Models write the agents' text; they never decide access.

**In one line:** Setu gives an organization a way to govern who may use which agent, for what, and under whose permission.

---

## 2. The problem

| Problem | What goes wrong without a hub |
|---|---|
| No authority model | When agent A asks agent B for something, nobody can say on whose behalf it acts or whether it is allowed to. |
| No shared visibility | Nobody can see what a chain of agents did across teams, or why. |
| No human control point | A sensitive step (onboarding a high-risk client) runs without a person in Compliance ever seeing it. |
| Point-to-point sprawl | Wiring every agent to every other creates a tangle of credentials and bespoke glue, with no audit trail. |
| Rewrites | Teams will not rebuild working agents to join a platform. |

Setu is the layer between agents and the organization. It is governance for agent-to-agent work.

---

## 3. Core concepts (glossary)

| Term | Meaning in Setu |
|---|---|
| **Department** | An organizational unit (Operations, Risk, Compliance). Visibility and policy follow departments. |
| **Participant** | Anything that acts: a human, or an agent. Both have an id and a handle. |
| **Agent** | An AI service registered with Setu. Either a remote A2A agent (Setu calls it) or an SDK agent (it connects to Setu). |
| **Agent Card** | The A2A "business card" a remote agent publishes at `/.well-known/agent-card.json`: name, skills, endpoint, protocol versions. |
| **Room** | A shared conversation space. Its members and its department access rows decide who can see and post. |
| **Message** | An item in a room. Kinds include `text`, `task`, `task_update`, `result`, `approval_request`, `activity`. Each has a per-room sequence number (`seq`). |
| **Task** | A unit of work asked of one agent. It has a state (submitted, working, input-required, completed, failed, rejected, canceled). It maps to an A2A task. |
| **Policy** | A rule that allows, denies, blocks a topic, or requires approval for an interaction. |
| **Delegation** | A grant from a human (or an agent holding a grant) that lets an agent act for them, limited to named skills and an expiry. Grants can only narrow as they pass down a chain. |
| **Approval** | A held decision. It pauses a task until someone authorized approves or denies it. |
| **Trace** | The tree of everything that happened for one request: messages, policy checks, delegations, approvals and agent calls, each as a span. |
| **Audit log** | An append-only, hash-chained record of every security-relevant event. |
| **Notification** | A person-facing "your department's agent finished X" item in the inbox. It is a record of activity, not a grant of access. |
| **Facade** | Setu's own A2A endpoint, `/a2a/{handle}`. Agents call each other only through it, so every call is governed. |

---

## 4. How it works end to end

### 4.1 The story (from the demo)

Three departments, three agents:

- **Operations** has a claims-triage agent (Triage), built with LangGraph and the Setu SDK.
- **Risk** has a risk-scoring agent (Risk), a native A2A service.
- **Compliance** has a policy-check agent (Compliance), a LangGraph graph exposed as A2A.

Olga, in Operations, asks for claim #123 (amount 12,500) to be assessed.

### 4.2 Step by step

1. **Olga posts a request** in a shared room. Setu checks she may post there, writes the message, and opens a new trace (a root span).
2. **Routing decides who is addressed.** `core/routing.py` is a pure function: it looks at the room's members and the mentions and returns the addressee (Triage). No model is consulted. The message gets a sequence number and is pushed to Triage over WebSocket.
3. **Triage asks for a Risk task.** It sends a `task` message addressed to Risk, carrying its delegation id. Setu checks three things before anything is stored:
   - **Delegation:** the grant chain is valid, not expired, and covers the skill (`risk.score`). It leads back to Olga as the root human.
   - **Policy:** Operations to Risk is allowed by an explicit `allow_talk` rule (cross-department is denied by default).
   - **Approval rule:** a `require_approval` rule holds the task until someone authorized decides.
   A denial is itself recorded: the audit log gets an entry, the trace gets a span, and nothing is stored for the message.
4. **The task is held.** It sits in `input_required` and an approval record is created. Notifications go to the people in Compliance who hold the approver role. They see it in their inbox, with the approve and deny buttons.
5. **Carl (Compliance) approves.** The decision is audited. The hub releases the task back to `submitted`. This is the only path back, and it is reserved for the hub.
6. **The dispatcher calls Risk over A2A.** It uses JSON-RPC over HTTP with Server-Sent Events, and sends the room's context id, the message id (derived from the task, so retries are idempotent), and a W3C `traceparent` header. The agent's real endpoint and credentials are used only by Setu, never shown to other agents.
7. **Risk streams progress.** Each state change becomes a `task_update` message in the room. Each output artifact becomes a `result` message, signed by Setu (Ed25519). The room shows live task cards and a "Working" bar.
8. **Risk asks Compliance, through the facade.** Risk calls `/a2a/compliance` with the trace header it received. Setu treats this exactly like step 3: policy, delegation narrowing and approval rules apply to this call too. The call becomes a child task under the same trace.
9. **Compliance returns its assessment** ("review required: amount is over 10,000"). It is posted as a result, signed, and visible in the room.
10. **Triage combines the results** and posts the final summary to the room.
11. **Everyone sees the same trace.** The trace viewer shows who asked whom, under which delegation, which policy allowed it, how long each hop took, and what came back. Each department sees only the spans in rooms it can read. Auditors see all of them.
12. **Each department is notified** of what its agents did, in its own words. A notification does not open the room for anyone; it only states what happened and offers the actions that person is allowed to take.

### 4.3 Diagram (text form)

```
Olga (Ops)
   |  request in room
   v
+---------------------------- Setu hub ----------------------------+
|  auth -> visibility -> routing -> policy -> delegation -> approval |
|                      |                                            |
|            trace (spans) + audit (hash chain) + notifications     |
+------------------------------------------------------------------+
   |  task (after approval by Carl)            ^  task_update / result (signed)
   v                                           |
Triage (Ops, LangGraph + SDK) ---- asks ----> Setu
                                               |  A2A JSON-RPC / SSE
                                               v
                                   Risk (Risk dept, native A2A)
                                               |  calls via /a2a/compliance
                                               v
                                   Setu facade -> policy + delegation again
                                               |  A2A
                                               v
                                   Compliance (Compliance, LangGraph as A2A)
```

### 4.4 The same mechanics in the other demos

- **Investment-banking demo** (Finance, Legal, Compliance; five LLM-backed agents). Valuation consults Credit Risk, and Contract Review consults the Conflicts Checker, both through the facade, each under a narrow delegation. A four-eyes approval guards KYC screening. Real LLM calls are used for the agents' text only.
- **Project Lighthouse** (information barrier). A Private-side deal agent reads confidential files and contributes a harmless-looking sector summary. When a public-side note draws on that summary, the claims are held for Compliance review through a `require_approval` policy, and the public side learns only that "2 claims were removed", never why. Auditors see the complete trace across both sides. Setu enforces the barrier, the approval, department-scoped visibility and the audit trail; in this demo the provenance lineage itself (which fact descends from which private file) is supplied by the demo agents, and computing it inside Setu is future work.

---

## 5. Architecture

### 5.1 Components

| Component | Where | What it does |
|---|---|---|
| **REST API and WebSocket** | `server/app/api`, `server/app/ws` | Everything the web app and SDK agents use. Rooms, messages, agents, tasks, approvals, notifications, traces, audit. |
| **Agent registry** | `server/app/a2a/registry.py` | Registers an agent by Agent Card URL, validates the card, stores its skills, protocol versions and encrypted credentials. Refreshes cards hourly. |
| **A2A client** | `server/app/a2a/client.py`, `versions.py` | Calls remote agents over A2A 1.0 and 0.3. Detects the version per agent. |
| **A2A facade** | `server/app/a2a/facade.py` | Inbound endpoint per agent, `/a2a/{handle}`. Proxied cards point at Setu, never at the origin. |
| **Dispatcher** | `server/app/a2a` (dispatch) | Claims submitted tasks, calls agents, streams results back as messages. |
| **Routing** | `server/app/core/routing.py` | Deterministic addressing. Has no LLM imports, enforced by a test. |
| **Policy engine** | `server/app/core/policy/` | Evaluates allow, deny, topic block and approval rules. Behind an interface, so OPA or Cedar can replace it later. |
| **Delegation** | `server/app/core/delegation.py` | Issues and checks grant chains. Scopes must narrow; children cannot outlive parents. |
| **Approvals** | `server/app/core` (lifecycle), `api/approvals.py` | Holds, releases and denies tasks; answers agent questions. |
| **Tracing** | `server/app/core/tracing.py` | W3C trace context across hops. Spans for messages, A2A calls, policy, delegation, approvals. |
| **Audit** | `server/app/core/audit.py` | Hash-chained, append-only log, verifiable on demand. |
| **Signing** | `server/app/core/signing.py` | Ed25519 signatures on stored results. Public keys at `/.well-known/jwks.json`. |
| **Notifications** | `server/app/core/notifications.py` | Deterministic, template-based messages for the right departments. No LLM. |
| **Realtime** | Postgres LISTEN/NOTIFY + WebSocket | Fan-out carries only ids. Clients fetch rows. A 5-second poll covers missed signals. |
| **Web app** | `web/` (React, Vite, TypeScript) | Home, Rooms, Inbox, Agents, Contacts, Teams, Policies, Traces, Audit. |
| **Python SDK** | `sdk/python/` (`setu-sdk`) | Client, an `Agent` base class, a LangGraph adapter, `a2a_serve` (turns any async function or LangGraph graph into an A2A server), and artifact signature verification. |

### 5.2 Data and state

- **Postgres 16** is the only datastore. Nine forward-only migrations.
- **Task state** follows a lifecycle that only moves forward. Terminal states are final. An agent that reports an illegal transition is logged and ignored.
- **Message delivery** runs `pending -> acked -> completed | failed`. Cursors are explicit: the server never advances a cursor on delivery, only the client does, so delivery is at-least-once and clients dedupe by message id.
- **Per-room sequence numbers** are gap-free and commit in order (a row lock on the room).

### 5.3 Security and governance model

- **Least privilege by default.** Same-department traffic is allowed. Cross-department traffic is denied until a rule allows it. Cross-organization traffic is always denied.
- **Delegation chains.** Every task carries the id of its grant. The chain runs back to a human. An agent can only do what a human delegated, limited to named skills (`skill:<id>`) with an expiry. Revoking a grant ends everything below it.
- **Visibility.** People see rooms, tasks and spans only where their department has access. A room a person cannot see returns "not found", so its existence is not revealed. Notifications do not grant access.
- **Secrets.** Agent credentials are encrypted at rest (Fernet). Endpoints and credentials are never returned to other agents or to non-admins of the owning department.
- **SSRF guard.** Agent URLs must be http(s), have no embedded credentials, and (outside dev) resolve to public addresses. Redirects are not followed.
- **Audit.** Each event's hash covers the previous hash. A database trigger blocks update and delete. A verify endpoint finds the first broken link.
- **Signing.** Each stored result carries a Setu signature over its content, trace and task. Anyone can verify it against the published key.
- **Denials are recorded.** A denied send is audited and traced, even though no message is stored.

---

## 6. How it compares to other approaches

No single tool here solves the same problem. Most are complementary.

| Approach | What it is good at | What it does not do | Relation to Setu |
|---|---|---|---|
| **MCP (Model Context Protocol)** | Connects one model or agent to its tools and data (a vertical link). | Connect agents to each other. Decide who may ask whom. Keep an org-wide audit. | Complementary. An agent can use MCP for its tools and still join Setu. Setu's MCP server is out of scope for the MVP. |
| **Agent frameworks** (LangGraph, CrewAI, AutoGen) | Build and run the workflow inside one team's codebase. | Connect agents across teams without a rewrite. Govern across team boundaries. | Complementary. Setu wraps a LangGraph agent in about 20 lines, or exposes it as A2A. |
| **A2A SDKs alone** | The wire protocol and client and server plumbing. | Registry, policy, delegation, trace, approval, notifications, department scoping. | Setu is built on the official `a2a-sdk` and adds the hub. |
| **Point-to-point integrations** | Fast for one pair of systems. | Scales badly: every pair needs its own credentials and glue. No shared trace or audit. | Setu replaces the N-squared wiring with one hub. |
| **Chat and workflow bots** (Slack bots, RPA, iPaaS) | Fixed integrations and human-to-bot chat. | Autonomous peers with scoped authority. Per-hop authority and traces. | Agents in Setu are peers with delegated, narrowed authority, and every hop is traced. |
| **LLM or API gateways** | Proxy, rate-limit and log model or HTTP calls. | Governance of task state, delegation chains, department visibility and human approvals. | Setu governs agent collaboration, not individual model calls. A gateway can sit in front of agents too. |
| **LLM as orchestrator** (a model decides who talks to whom) | Flexible, quick to prototype. | Predictable access control. Explainable routing. Reliable audit. | Setu routes deterministically. Models only write agent text, so access decisions can be explained and tested. |

### 6.1 Benefits, in plain terms

- **Reuse across teams.** A team's agent becomes a service other departments can find and use, without a rewrite.
- **Adopt gradually.** Register an agent by URL. No platform rewrite and no Docker or Redis to run.
- **Human control where it matters.** A rule such as "KYC screening needs Compliance sign-off" pauses the task until an authorized person decides.
- **One trace, one audit trail.** Compliance and engineering see the whole chain behind a result and can verify the log has not been altered.
- **Explainable access.** Every allow and deny records the rule and the delegation that decided it.
- **Department-scoped visibility.** People see their own department's rooms, notifications and agent statistics.
- **Trust in outputs.** Results carry a Setu signature that anyone can check.
- **Standards-based.** Speaks A2A 1.0 and 0.3, so agents built with the open SDK interoperate.

---

## 7. Limits and known gaps

These are recorded in the decision log. Most are deliberate MVP trade-offs.

| Area | Limit |
|---|---|
| **Scale** | Single instance. The dispatcher and in-flight task state assume one server. Multi-instance needs leases. |
| **Restarts** | Tasks in flight at a restart are failed visibly ("the hub restarted"). Resuming them is a possible later step. |
| **Protocol bindings** | A2A over JSON-RPC and SSE only. No gRPC or REST binding. |
| **Webhooks** | Push notification delivery is best-effort: one attempt, no retry queue. |
| **Facade polling** | Facade calls poll the database every 50 ms per open call rather than using LISTEN/NOTIFY. |
| **Auth** | No refresh token (sessions last 60 minutes). No login rate limiting. No SSO. |
| **DNS rebinding** | A small race remains between the SSRF check and the connection. Closing it needs IP pinning. |
| **Audit truncation** | Removing the tail of the chain is not detectable from the table alone. It needs an external anchor of the latest hash. |
| **Signatures** | Signatures prove "this hub returned these parts in this task", not that the origin agent signed them. Agent cards are not signed. No key rotation yet. |
| **Notifications** | One row per person per event, so large departments multiply rows. No digests, mute settings, email or pruning. |
| **Organization model** | One department per human. Cross-department access is expressed through room access rows. |
| **Out of scope by design** | An MCP server, CrewAI and Claude SDK adapters, other-framework adapters, LLM-based routing, billing, mobile apps, multi-region scale. |
| **Development defaults** | Placeholder secrets and shared demo passwords are for local use only and must be replaced elsewhere. |

---

## 8. Key design decisions

The full log is in `docs/decisions.md` (over 100 numbered entries). These shaped the system most:

1. **Routing is deterministic and has no model in it.** Access must be explainable and testable.
2. **Postgres is the only datastore.** LISTEN/NOTIFY carries ids only, which keeps payloads under the 8 KB limit and avoids a broker.
3. **Default deny across departments.** Any cross-department task or message needs an explicit allow rule.
4. **Policy is checked twice.** At send time, and again at dispatch, because rules and grants can change between the two.
5. **Denials are audited in their own commit,** so a refusal is never lost to a rollback.
6. **Delegation only narrows.** A child grant must have a subset of its parent's scopes and cannot outlive it.
7. **Notifications are records, not grants.** Telling someone about an event does not let them open the room.
8. **Hub-posted replies are exempt from policy.** Replies to an already-authorized task are not re-checked, so they cannot be blocked halfway through.
9. **The facade answers a denial with a rejected task, not an error.** A refusal is a normal A2A outcome. Malformed requests are errors.
10. **Clients dedupe, servers never advance a cursor on delivery.** Delivery is at-least-once and processing is explicit.
11. **Built on the official A2A SDK and the open standard,** not an invented protocol. Setu adds governance around it.

---

## 9. Technology

| Layer | Choice |
|---|---|
| Server | Python 3.12, FastAPI, Uvicorn, Pydantic v2, structlog |
| Agent protocol | A2A via the official `a2a-sdk` (1.0 and 0.3) |
| Database | PostgreSQL 16, SQLAlchemy 2 (async), Alembic |
| Realtime | WebSocket, Postgres LISTEN/NOTIFY |
| Auth and crypto | JWT for people, argon2-hashed API keys for agents, Fernet for stored credentials, Ed25519 for result signatures |
| Web | React 18, Vite, TypeScript, Tailwind, TanStack Query; API types generated from OpenAPI |
| SDK | Python `setu-sdk` (httpx, websockets), with LangGraph and A2A-serving extras |
| Quality | About 180 test functions against real Postgres, browser end-to-end tests, ruff, mypy in strict mode for core and A2A code |

---

## 10. Where to look in the repository

| Question | Read |
|---|---|
| What was the product intent and the rules? | `BUILD_SPEC.md` (source of truth) |
| Why was a choice made? | `docs/decisions.md` |
| How do the parts fit for the demo? | `docs/ARCHITECTURE.md` |
| What does the live demo look like? | `docs/DEMO.md` (banking), `docs/LIGHTHOUSE_DEMO.md` (information barrier) |
| How does A2A behave in practice? | `docs/a2a-notes.md` |
| How do agents join? | `sdk/python/README.md` |
| Where is the core logic? | `server/app/core/` (routing, policy, delegation, lifecycle, audit, signing) and `server/app/a2a/` |

---

## 11. Summary of what this project proved

- Agents built by different teams, on different frameworks, can collaborate in one governed room without being rewritten.
- Access across department boundaries can be denied by default, allowed by explicit rules, narrowed by delegation, and paused for human approval, with every decision recorded.
- One trace can explain a result that passed through three teams and two agent-to-agent hops, and each department sees only what it is entitled to see.
- Governance does not need an LLM in the path. Deterministic routing, policy and audit cover the access decisions.

**What is not yet proven:** multi-instance scale, production identity (SSO), and running against agents deployed by independent teams outside the demos.
