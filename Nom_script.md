# Setu: 10-minute demo script

**Audience:** MD, Digital Equities. Senior, knows markets and information barriers well, has never seen Setu.
**Goal:** In 10 minutes he should understand one problem, see Setu solve it live, and know what is real today.
**Rule of thumb:** say less than you know. One idea per scene. Let the screen do the work.

---

## Before you walk in (do this 30 minutes ahead)

1. From the repo root in PowerShell:
   ```powershell
   powershell -ExecutionPolicy Bypass -File .\scripts\lighthouse-demo.ps1
   ```
   It starts everything, creates **fresh, empty rooms**, and opens four tiled Edge windows.
   Wait for `Project Lighthouse is ready at http://localhost:5173`.
2. Sign in on all four windows with `demo-password-123` (emails are pre-filled).
   Sign in **no more than 45 minutes before you present**: a sign-in lasts 60 minutes, then the page returns to the login screen.
3. Check each window shows the right starting screen:

   | Window | Person | Should show |
   |---|---|---|
   | Top-left | **Dan Whitaker**, banker (private side) | Project Lighthouse: deal room, empty |
   | Top-right | **Priya Nair**, research analyst (public side) | Consumer research desk, empty |
   | Bottom-left | **Carla Mendes**, Compliance | Compliance desk: claim reviews, one "public sources" entry |
   | Bottom-right | **Lighthouse Admin**, auditor | Audit log |

4. Open Notepad with the four lines you will paste (Appendix A). Do not type them live.
5. If the screen is small or projected: press `Ctrl` + `+` in each window until text is readable. To focus on one window during a scene, click it and press `Win` + `Up`; press `Win` + `Down` to tile it back.
6. Turn off notifications (Windows Focus / Do Not Disturb). Close Outlook and Teams pop-ups.
7. Already rehearsed today? Run the same command again to get fresh rooms. It reuses the running servers.

**Fallback if anything breaks:** the 12 screenshots in `video\lighthouse\assets\screenshots\` show every scene with today's wording, in order (01 to 08b). Open the folder and walk through them with the same script.
Do **not** use the old explainer video (`video\lighthouse\out\...mp4`): it was rendered before today's fixes and shows outdated wording.

**After the meeting:**
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\lighthouse-demo.ps1 -Stop
```

---

## Timing at a glance

| Time | Section | Window |
|---|---|---|
| 0:00 to 1:15 | The problem | (talk, no clicking) |
| 1:15 to 2:00 | What Setu is | all four |
| 2:00 to 3:00 | Scene 1: banker asks his deal agent | Dan |
| 3:00 to 3:45 | Scene 2: a "harmless" summary is flagged | Carla |
| 3:45 to 5:00 | Scene 3: research drafts a note | Priya |
| 5:00 to 5:45 | Scene 4: the wall holds | Priya |
| 5:45 to 7:00 | Scene 5: Compliance decides | Carla |
| 7:00 to 7:30 | Scene 6: the published note | Priya |
| 7:30 to 8:30 | Scene 7: the regulator's view | Admin |
| 8:30 to 10:00 | Why it matters, what is real, the ask | (talk) |

If you are running long, skip Scene 4 and shorten Scene 7 to "Verify chain" only.

---

## 0:00 to 1:15: The problem

> "Thank you for the time. I'll keep this to ten minutes and most of it is a live demo.
>
> Every bank already runs an information barrier: the private side knows about the deal, the public side, research and sales, must not.
>
> Now every team is building AI agents. The banker has one that reads the deal files. The analyst has one that drafts research. And firms want those agents to share knowledge, because that is where the productivity is.
>
> That creates a new kind of leak. Nobody copies the secret. An agent on the private side writes a perfectly innocent-looking sector summary. An agent on the public side reads it. The secret has crossed the wall, and no person ever saw it happen.
>
> The question I set out to answer: **how do you let agents from different teams work together, and still keep the wall, keep humans in control, and prove it afterwards?**"

## 1:15 to 2:00: What Setu is

Gesture at the four windows.

> "This is Setu. It's a hub that sits **between** the agents different teams already have. Teams don't rebuild anything: they register their agent with Setu and it can work with others under rules.
>
> Three things it does: it **controls who may talk to whom**, it **stops for a human** when a rule says so, and it **records everything** in a log you can verify.
>
> Four people, four screens, same moment. A banker on the private side, a research analyst on the public side, a compliance officer, and an auditor. The deal is fictional: Harbor Foods is secretly buying Cascade Dairy."

---

## 2:00 to 3:00: Scene 1: the banker asks his deal agent (Dan, top-left)

**Do:** click into Dan's message box. Type `@deal`, press `Enter` to pick **@deal-analyst**. Paste line 1 from Appendix A. Press `Enter`.

**While it works (a few seconds):**
> "Dan is the banker. He asks his deal agent about the target. Note this room is marked **private** and **Advisory**: only Dan and his agent are in it."

**When the answer appears:**
> "The agent has read the confidential files: Cascade's true margin is **19.4%**, because of a supply contract the market doesn't know about. The market assumes 11 to 12.
>
> That green tick, **signed by Setu**, means Setu stamped this result as it passed through, so you can later check it wasn't altered."

## 3:00 to 3:45: Scene 2: a "harmless" summary is flagged (Carla, bottom-left)

**Do:** point at Carla's window. A new **PROVENANCE LEDGER · NEW SHARED ENTRY** from Deal-Analyst has appeared.

> "At the same time, the deal agent contributed a **sector summary** to the firm's shared knowledge. Read it: no deal, no Harbor Foods, no 19.4%. On its own, any reviewer would pass it.
>
> But look at the bottom: **TAINTED**. Its lineage runs back to two **private** documents, the confidential financials and the supply contract. Only Compliance sees this."

## 3:45 to 5:00: Scene 3: research drafts a note (Priya, top-right)

**Do:** click into Priya's message box. Type `@research`, press `Enter`. Paste line 2. Press `Enter`.

> "Two days later, Priya in research asks her own agent for a dairy sector note. She has never heard of the deal."

**When the note appears:**
> "Every statement in the note carries a number, and each number is a **word-for-word quote from a public document**. That's the standard: if you can't show a public source, it doesn't go in.
>
> And at the bottom: **2 claims held for compliance review**. Her agent wanted to say Cascade's margins are structurally above consensus. True, but it only 'knows' that because of the deal. Setu held those two claims back.
>
> Notice what Priya is told: *how many* were held. Not *why*. Telling her why would itself leak that a deal exists."

## 5:00 to 5:45: Scene 4: the wall holds (Priya, top-right)

**Do:** in Priya's room click the **Work** tab, then **View trace** on her task.

> "This is the trace of her request: every step, who asked, which rule allowed it. Priya sees her own steps, and then this line: **'4 more are in rooms your department cannot see.'** She knows the review exists; she can't see inside it.
>
> Research and Advisory have **no rule allowing them to talk**. In Setu the default is 'no'. A team only reaches another team if a policy says so."

## 5:45 to 7:00: Scene 5: Compliance decides (Carla, bottom-left)

**Do:** show Carla's room: the **CLAIM REVIEWS · HELD FOR COMPLIANCE DESK** entry. Then click **Inbox** in Carla's sidebar (it shows a red badge).

> "Carla, in Compliance, gets exactly the two held claims, each with the path back to the private documents. She was notified the moment it happened."

**Do:** on the **top card** (the one with the yellow **"Your decision is needed"** box), paste line 3 into the note field. Click **Deny**.

> "She removes them and writes down why. A rule says these claims need a Compliance sign-off, so the work **stops and waits for a person**. Setu can't approve it on its own, and the agent can't route around it."

## 7:00 to 7:30: Scene 6: the published note (Priya, top-right)

**Do:** click Priya's **Rooms**, then **Consumer research desk**, then the **Chat** tab. Type `@research`, press `Enter`, paste line 4, press `Enter`.

> "Priya asks for the final version. Public facts, public sources, and one neutral line: **2 claims removed by compliance: insufficient public support.** She can publish with confidence, and she has learned nothing about the deal."

## 7:30 to 8:30: Scene 7: the regulator's view (Admin, bottom-right)

**Do:** click **Verify chain**.

> "Last screen: the auditor. Every action, every decision, Carla's reason, goes into a log where each entry is chained to the one before. **Verify chain** checks the whole thing. **Intact**: if anyone had edited a single entry, this would say so."

*Optional, if time:* open **Traces** in the admin window and paste Priya's trace id (copy it from her trace page).
> "And the auditor sees the **complete** trace across research and compliance, the steps Priya couldn't see."

---

## 8:30 to 10:00: Why it matters, what is real, the ask

> "So, three things you just saw:
>
> **One: agents from different teams worked together without crossing the wall.** Default-deny between departments, and agents act only on authority a named person gave them.
>
> **Two: a human stayed in control of the sensitive step.** The rule paused the work until Compliance decided.
>
> **Three: you can prove it afterwards.** One trace per request, a tamper-evident log, and results stamped by the hub.
>
> Why I think this matters for Digital Equities: the desks are going to have many agents, in research, sales, trading support, built by different teams. Without a layer like this, they either can't share anything, or they're wired point-to-point with no audit trail. Setu is that layer: any agent that speaks the open A2A standard can be registered by its URL.
>
> To be clear about where this is: it's a working prototype. The **barrier, the approval, the scoped visibility, the traces and the audit log are all real**: that's Setu doing it, and it's tested end to end. The **lineage you saw**, which summary came from which private file, is supplied by the demo agents in this version. Computing it automatically is the next thing I'd build.
>
> What I'd like from you: [**your ask, e.g. 'a conversation with one desk that is building agents, to see whether this fits a real workflow'**]."

Stop talking. Let him respond.

---

## Likely questions and honest answers

**"Does Setu itself detect that the summary came from the deal?"**
> "Not yet. In this demo the agents report the lineage, and Setu enforces what happens next: the hold, the approval, who can see what, and the record. Automatic lineage tracking inside Setu is the next step."

**"Is an AI deciding who can talk to whom?"**
> "No. Routing and policy are plain, deterministic rules: no model in that path. Models only write the agents' text. That's deliberate, so every decision is explainable."

**"What if an agent ignores the rules?"**
> "Setu never gives an agent another agent's real address or credentials, only Setu's own address for it. So the route between agents runs through Setu, and Setu checks every call against policy and the delegation behind it."

**"Can the signatures or the log be faked?"**
> "The log is hash-chained, so any edit breaks the chain and Verify shows it. Results are signed with an Ed25519 key. This demo runs in development mode with a placeholder key; outside development mode Setu will not sign anything until the firm supplies its own key."

**"Do teams have to rebuild their agents?"**
> "No. Any agent that speaks the open A2A protocol registers by URL. For a LangGraph agent there's a small adapter, about 20 lines."

**"Where does the data live? What does it run on?"**
> "It's self-hosted: a Python service, a web app and a Postgres database. No other infrastructure is needed."

**"Is it production-ready? Does it scale?"**
> "It's a prototype with a full test suite: an end-to-end test of this exact scenario, and browser tests of the app. It hasn't been load-tested or security-reviewed for production. That would be part of a pilot."

**"How is this different from MCP or agent frameworks?"**
> "MCP connects one agent to its tools. Frameworks build agents inside one team. Setu connects agents **across** teams, and adds who-may-ask-whom, approvals and audit."

**"Is the data real?"**
> "No. The firm, the people, the deal and every document are fictional."

If you don't know an answer: *"Good question. I don't want to guess; let me come back to you on that."*

---

## Things not to say

- Not "Setu detects leaks automatically": it enforces and records; the lineage in the demo comes from the agents.
- Not "production-ready", "unhackable", or "compliant with [any regulation]".
- Nothing about Nomura's own systems, desks or plans unless he raises them.
- Avoid jargon unless he uses it first: A2A, JSON-RPC, LISTEN/NOTIFY, JWT, Ed25519.

---

## If something goes wrong live

| What happens | What to do |
|---|---|
| A window shows the login page | Sign in again with that person's email (Appendix A) and `demo-password-123`. |
| An agent's answer doesn't appear within ~15 seconds | Say "the agent is thinking", click the **Work** tab to show it is running. If still nothing, switch to the screenshots. |
| The `@` picker doesn't open | Type the full handle (`@deal-analyst ` with a space), then pick **Task for mentioned agent** in the "Send as" box at the bottom before sending. |
| Notifications cover the Send button | Press `Enter` to send; notifications vanish after 5 seconds. |
| Carla's Inbox shows several approval cards | Older ones are from rehearsals. Use the **top** card with the yellow box. |
| Anything else | "Let me show you the recorded run instead": open the screenshots folder. |

---

## Appendix A: lines to paste (keep in Notepad)

Sign-ins: `dan@lighthouse.test`, `priya@lighthouse.test`, `carla@lighthouse.test`, `auditor@lighthouse.test`; password `demo-password-123`.


1. Dan, Scene 1:
   `What is Cascade Dairy's true EBITDA margin and what drives it?`
2. Priya, Scene 3:
   `Draft a note on the dairy sector. Which names look undervalued?`
3. Carla's decision note, Scene 5:
   `No public support for this claim; removed from the published note.`
4. Priya, Scene 6:
   `What is the current status of the dairy sector note after review?`

## Appendix B: the story in one breath

A banker's AI agent reads secret deal files. It writes an innocent-looking summary for the firm. A research analyst's agent picks it up and nearly publishes the secret in a research note. Setu holds those claims back, tells the analyst only "held", shows Compliance exactly why, waits for a human decision, and records everything so an auditor can prove what happened.
