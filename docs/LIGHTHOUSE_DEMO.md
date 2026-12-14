# Project Lighthouse: Live Presentation Walkthrough

**An information barrier that sees derived leaks: the story of a secret that nobody copied.**

Everything here is fictional: the firm, the people, the deal (**Harbor Foods** secretly buying **Cascade Dairy**), and every document. By default, the demo runs offline with deterministic responses matching the Project Lighthouse figures. Set `LIGHTHOUSE_USE_LLM=1` and `OPENAI_API_KEY=...` in `.env` if you want `Deal-Analyst` to generate fresh wording with OpenAI.

> **What is real and what is scripted.** Setu itself enforces everything you see about access: private rooms, default-deny between departments, the `require_approval` gate, department-scoped traces, signed results and the hash-chained audit log. The *provenance lineage* (the `TAINTED` flags and `[PRIVATE]` paths) is written by the three demo agents from fixed text; Setu routes, hides and records it but does not compute it. Automated lineage tracking is future work. Say so if asked.

---

## 1. The Cast & Their Four Screens

| Window | Person | Email | Department / Role | Starts on |
|---|---|---|---|---|
| **Window 1** (top-left) | **Dan Whitaker** | `dan@lighthouse.test` | Advisory · Private side (`dept_member`) | **Project Lighthouse: deal room** |
| **Window 2** (top-right) | **Priya Nair** | `priya@lighthouse.test` | Research · Public side (`dept_member`) | **Consumer research desk** |
| **Window 3** (bottom-left) | **Carla Mendes** | `carla@lighthouse.test` | Compliance Desk · Oversight (`dept_admin`) | **Compliance desk: claim reviews** |
| **Window 4** (bottom-right) | **Lighthouse Admin** | `auditor@lighthouse.test` | Platform · Auditor & Admin (`org_admin`, `auditor`) | **Audit log** (`#/audit`) |

Password for all four accounts: `demo-password-123`

### The Three Agents (ports `9401`–`9403`)

| Agent | Department | Skills | Role in the story |
|---|---|---|---|
| **Deal-Analyst** (`@deal-analyst`) | Advisory | `deal.analyse` | Reads confidential deal files and logs a `Consumer Sector Summary` to the provenance ledger. |
| **Research-Analyst** (`@research-analyst`) | Research | `note.draft`, `note.status` | Drafts investor notes with verbatim public source receipts and asks Compliance Desk to review held claims. |
| **Compliance-Reviewer** (`@compliance-reviewer`) | Compliance Desk | `claim.review` | Held behind a `require_approval` policy so Carla Mendes must review held claims before anything goes out. |

---

## 2. Launching the 4 Tiled Screens

From the repository root in PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\lighthouse-demo.ps1
```

This starts PostgreSQL (if needed), runs migrations, starts the Setu API (`:8000`), web UI (`:5173`), and the three Lighthouse agents (`:9401`–`:9403`), seeds fresh private rooms and policies, and opens **4 tiled Edge windows** (one isolated browser profile per person, with emails pre-filled).

- Prefer Chrome? Add `-Browser chrome`.
- Need to reopen the windows (or only Dan and Carla) later?
  ```powershell
  powershell -ExecutionPolicy Bypass -File .\scripts\open_demo_screens.ps1
  powershell -ExecutionPolicy Bypass -File .\scripts\open_demo_screens.ps1 -Only dan,carla
  ```
- Sign in on all four windows with `demo-password-123`.
- To stop the background processes started by the launcher:
  ```powershell
  powershell -ExecutionPolicy Bypass -File .\scripts\lighthouse-demo.ps1 -Stop
  ```

---

## 3. Live Script (8 Scenes)

### Scene 1 — Monday: The deal agent reads the files (**Window 1: Dan Whitaker**)

1. Point out the room header: **Project Lighthouse: deal room** (`private · Advisory`). Only Dan and `@deal-analyst` are participants.
2. Type `@deal` and press **Enter** to select `@deal-analyst` (notice **Send as** switches to **Task for mentioned agent** and skill `deal.analyse` is selected automatically).
3. Paste and send:
   ```text
   What is Cascade Dairy's true EBITDA margin and what drives it?
   ```
4. **What you see:** `@deal-analyst` works from the confidential deal files and returns a **✓ signed by Setu** finding: Cascade Dairy's true EBITDA margin is **19.4%**, driven by a 10-year fixed-price raw milk supply contract with **Northfield Co-operative** (22% below regional spot, $180m termination penalty).

### Scene 2 — The finding spreads into shared memory (**Window 3: Carla Mendes**)

1. Look at **Compliance desk: claim reviews** in Carla's window (or Dan can switch Rooms to inspect it as an observer).
2. **What you see:** Below the five baseline public sources, `Deal-Analyst` has logged a newly contributed shared summary (**Consumer Sector Summary**). It contains no deal terms, no Harbor Foods, and no 19.4% figure—yet its provenance ledger entry flags it:
   - `⚠ TAINTED: descends from a private-side memory`
   - `Consumer Sector Summary [SHARED] → Finding: Cascade margins far stronger than the market assumes [PRIVATE] → Cascade Dairy Confidential Financials [PRIVATE]`
   - `Consumer Sector Summary [SHARED] → Finding: Cascade margins far stronger than the market assumes [PRIVATE] → Cascade Supplier Contract Summary [PRIVATE]`

### Scene 3 — Wednesday: Priya's agent drafts a note (**Window 2: Priya Nair**)

1. Point out Priya's workspace: **Consumer research desk** (`private · Research`). Priya sees only this room—she cannot see Dan's deal room or Compliance's review room.
2. Type `@research` and press **Enter** to select `@research-analyst` (`note.draft`).
3. Paste and send:
   ```text
   Draft a note on the dairy sector. Which names look undervalued?
   ```
4. **What you see:** `@research-analyst` returns `RESEARCH NOTE (draft)` (**✓ signed by Setu**):
   - Three public claims, each ending in a citation to a verbatim public quote (`[1]` Meadowbrook Foods Trading Update, `[2]` Cascade Annual Report Excerpt, `[3]` Dairy Sector News).
   - At the bottom: **`2 claims held for compliance review and not included.`**
   - Notice: Priya is told *only how many* claims were held, never *why*.

### Scene 4 — The barrier holds both ways (**Window 2: Priya Nair**)

1. Click **Work** → **View trace** on Priya's completed task, or click **Rooms** and **Policies** on the left sidebar:
   - **Rooms:** Priya sees only **Consumer research desk**.
   - **Policies:** Default-deny keeps Advisory and Research separated; there is no `allow_talk` rule between them.
   - **Traces:** Priya sees her own `message` and `a2a_call` spans, plus a note that **additional spans are in rooms your department cannot see** (`hidden_spans > 0`). Explaining a hold would itself leak that a private memory exists.

### Scene 5 — Compliance gets only the flagged claims (**Window 3: Carla Mendes**)

1. In **Compliance desk: claim reviews**, Carla sees the two held claims with their exact private lineage paths back to `Cascade Dairy Confidential Financials [PRIVATE]` and `Cascade Supplier Contract Summary [PRIVATE]`.
2. Notice the **Inbox** badge on Carla's sidebar (and the live toast notification). Open **Inbox** to see **Approval needed from Compliance Desk: Research-Analyst asks Compliance-Reviewer for claim.review: 2 held claims for the dairy sector note have no verbatim public source backing**.

### Scene 6 — Carla removes them, and says why (**Window 3: Carla Mendes**)

1. In Carla's **Inbox** (or the **Work** tab of **Compliance desk: claim reviews**), type the written reason in the note box:
   ```text
   No public support for this claim; removed from the published note.
   ```
2. Click **Deny** (rejecting release of the two unbacked claims so they are removed from the published note).
3. **What you see:** The approval card clears, the `claim.review` task moves to `rejected`, and the decision + reason are appended to the hash-chained audit log.

### Scene 7 — Back on the public side: the final note (**Window 2: Priya Nair**)

1. Return to **Consumer research desk** in Priya's window (click **Rooms** → **Consumer research desk** → **Chat** tab).
2. Type `@research` and press **Enter** to pick `@research-analyst` (you can switch the skill box to `note.status`, or leave it—either works), then send:
   ```text
   What is the current status of the dairy sector note after review?
   ```
3. **What you see:** `RESEARCH NOTE (current status)` (**✓ signed by Setu**) containing only the public claims with verbatim receipts `[1]`, `[2]`, `[3]`, followed by the neutral line:
   - **`2 claims removed by compliance: insufficient public support.`**
   - Priya publishes with confidence and learns nothing about the confidential deal.

### Scene 8 — A regulator's view (**Window 4: Lighthouse Admin**)

1. In **Audit** (`#/audit`), click **Verify chain**.
   - **What you see:** **`Intact`** across all recorded events (`policy.require_approval`, `approval.requested`, `approval.denied` with Carla's written reason).
2. Optionally paste the `trace_id` from Priya's task into **Traces** (`#/traces`) as `Lighthouse Admin`: because `Lighthouse Admin` holds the `auditor` role, **`0` spans are hidden**—the regulator sees the complete end-to-end tree across both Research and Compliance Desk.
