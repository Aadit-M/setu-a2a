# Project Lighthouse on Setu: explainer script and storyboard

_An information barrier that sees derived leaks: the story of a secret that nobody copied._

Generated from `narration.json` by `generate_voiceover.py`; edit the JSON, not this file.
Voice: ElevenLabs Brian (eleven_turbo_v2_5) · total narration 261s (video adds ~1.2s per scene for transitions).

## 1 · The problem

### `problem` (0:00–0:35)

**On screen:** Title card, then the problem in one line: a firewall stops people opening folders, not agents paraphrasing what they read. Cast cards for Dan, Priya, Carla and the Auditor; the fictional Harbor Foods / Cascade Dairy deal.

> Every investment bank runs a Chinese wall. Private-side deal teams know things that public-side research must never publish. Traditional barriers stop a person opening the wrong folder. They do not stop an AI agent that read a confidential file from paraphrasing it into a harmless-looking summary. This is Project Lighthouse: the story of a secret that nobody copied. Harbor Foods is secretly buying Cascade Dairy. Dan works the deal in Advisory. Priya writes research on the public side. Carla sits on the Compliance Desk. And an auditor has to prove what happened. Everything here is fictional.

## 2 · Architecture

### `architecture` (0:35–1:14)

**On screen:** Animated diagram: three independently hosted A2A agents (:9401, :9402, :9403) connect only to Setu in the middle. Setu's six controls light up in turn. Banner: no LLM in the governance path.

> Three agents, each hosted independently: Deal-Analyst on port 9401, Research-Analyst on 9402, and Compliance-Reviewer on 9403. They never talk to each other directly. Every call goes through Setu. Setu speaks A2A on both sides, checks a deterministic policy engine, verifies a delegation rooted in a real person, pauses for four-eyes approval when a rule demands it, signs every result with Ed25519, and appends every decision to a hash-chained audit log. No language model sits anywhere in that governance path.

## 3 · Live walkthrough

### `s1` (1:14–1:36)

**On screen:** 01-dan-deal-room.png. Callouts: private Advisory room; 19.4% and Northfield Co-operative; signed by Setu.

> Monday. Dan asks the deal agent for Cascade Dairy's true EBITDA margin. The room is private, Advisory only. The answer comes from the confidential files: 19.4%, driven by a below-market milk contract with Northfield Co-operative. Setu signs the result, so Dan knows exactly which agent said exactly this.

### `s2` (1:36–1:57)

**On screen:** 02-tainted-summary.png. Callouts: shared-memory contribution by Deal-Analyst; summary with no deal terms; TAINTED lineage to two PRIVATE files.

> Then the finding spreads. The deal agent contributes a Consumer Sector Summary to shared memory. It names no deal, no buyer, and no margin figure. A keyword filter would let it through. Setu does not, because it tracks lineage, not words. The summary descends from two private documents, so it is flagged as tainted.

### `s3` (1:57–2:15)

**On screen:** 03-priya-draft-note.png. Callouts: public-side Research room; verbatim public receipts [1] to [3]; 2 claims held; signed by Setu.

> Wednesday. Priya asks her research agent to draft a note on the dairy sector. Every claim that ships carries a numbered, verbatim public quote. Two claims could only be supported by the tainted summary, so they are held for compliance review. Priya is told how many, never why.

### `s4` (2:15–2:31)

**On screen:** 04-priya-hidden-trace.png then 04b-priya-rooms-isolated.png. Callouts: amber line that 4 more steps are hidden; only her own spans; a single room in her list.

> The barrier holds both ways. Priya's trace shows her own steps, plus one line saying that more are in rooms her department cannot see. Her room list shows only her own desk. Explaining the hold would itself leak that a private memory exists.

### `s5` (2:31–2:46)

**On screen:** 05-carla-held-claims-and-inbox.png then 05b-carla-inbox-approval.png. Callouts: only the 2 held claims; exact private lineage paths; approval card with Approve / Deny.

> Carla, on the Compliance Desk, sees exactly the two held claims, with every private lineage path spelled out. A require-approval policy has paused the research agent's request, and her inbox asks for a decision.

### `s6` (2:46–2:58)

**On screen:** 06-carla-denied-reason.png then 06b-carla-decision-recorded.png. Callouts: the written reason; Deny; claim.review rejected.

> She denies release, and writes down why: no public support, removed from the published note. The review task is rejected, and her reason goes into the audit trail.

### `s7` (2:58–3:15)

**On screen:** 07-priya-final-note.png. Callouts: current-status note; public receipts only; neutral removal line; signed by Setu.

> Back on the public side, Priya asks for the note's status. She gets a signed final note with only public receipts, and one neutral line: two claims removed by compliance, insufficient public support. She publishes with confidence, and learns nothing about the deal.

### `s8` (3:15–3:36)

**On screen:** 08-auditor-verify-chain.png then 08b-auditor-full-trace.png. Callouts: Intact; approval.denied by Carla; her note on the chain; hash and previous hash; 7 of 7 steps, nothing hidden.

> Finally, the regulator's view. The auditor verifies the hash chain: intact, every link matches. Carla's denial and her written reason are right there. And on the same trace Priya saw, the auditor sees every step with nothing hidden: the delegation, the policy that required approval, and the denial.

## 4 · Why A2A + Setu

### `why` (3:36–4:19)

**On screen:** Three animated comparison cards: plain REST/gRPC vs A2A; MCP alone (vertical, agent-to-tool) vs A2A (horizontal, agent-to-agent); single-framework multi-agent vs federated A2A with Setu as control plane.

> Why not build this with what we have? With plain REST or gRPC, every agent needs its own polling and webhooks. A2A gives standard Agent Card discovery, streaming progress, tasks that can pause for input, and structured artifacts. MCP alone is vertical: it connects one agent to its tools. Giving Research MCP access to the deal room would break the wall. A2A is horizontal, agent to agent, across trust boundaries. And a single-framework multi-agent system assumes one codebase and shared memory: that breaks across departments and vendors. A2A keeps each team autonomous, and Setu is the shared control plane.

## 5 · Business benefits

### `close` (4:19–4:34)

**On screen:** Four benefit tiles appear in turn, then the closing title.

> So: AI speed, without surrendering the Chinese wall. Humans step in only on the exceptions. Need-to-know is enforced in both directions. And every decision carries cryptographic, regulator-ready proof. Project Lighthouse, on Setu.

**Running time:** about 4:34.
