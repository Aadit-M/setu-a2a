# Setu architecture

This document includes two views of the same cross-department demo:

1. A full architecture view showing Setu's main components.
2. A simplified business view showing how Olga's request moves.

## 1. Full architecture view

This view shows the cross-department demo from Olga's request through the
Triage, Risk and Compliance agents.

```mermaid
flowchart LR
    Olga["Olga<br/>Operations user"]
    Carl["Carl<br/>Compliance approver"]
    UI["Setu web app<br/>Rooms + Inbox"]

    subgraph Setu["Setu hub"]
        API["REST API + WebSocket"]
        Control["Control plane<br/>routing · policy · delegation · approvals"]
        Trace["Trace + audit<br/>one trace across every hop"]
        Registry["Agent registry<br/>Agent Cards + credentials"]
        Facade["A2A facade<br/>/a2a/{agent_handle}"]
        Dispatcher["Task dispatcher<br/>status + streaming + artifacts"]
    end

    subgraph Agents["Department-owned agents"]
        Triage["Triage Agent<br/>LangGraph + Setu SDK"]
        Risk["Risk Agent<br/>native a2a-sdk"]
        Compliance["Compliance Agent<br/>LangGraph wrapped as A2A"]
    end

    Olga -->|"sign in, send claim request"| UI
    UI <-->|"REST + WebSocket"| API
    API --> Control
    Control --> Trace
    Control --> Dispatcher

    Registry -.->|"register by Agent Card URL"| Risk
    Registry -.->|"register by Agent Card URL"| Compliance
    Registry -.->|"stores endpoint + protected credentials"| Dispatcher

    API -->|"room message addressed to Triage"| Triage
    Triage <-->|"Setu SDK: room task + result"| API

    Dispatcher -->|"A2A 1.0 JSON-RPC / SSE"| Risk
    Risk -->|"A2A SendMessage<br/>through Setu facade"| Facade
    Facade --> Control
    Control --> Trace
    Facade --> Dispatcher
    Dispatcher -->|"A2A 1.0 JSON-RPC / SSE"| Compliance

    Carl -->|"approve or reject"| UI
    UI -->|"approval decision"| API
    API --> Control

    Compliance -->|"A2A task result"| Dispatcher
    Dispatcher -->|"Risk result + Compliance result"| Triage
    Triage -->|"final business summary"| API
    API --> UI

    classDef human fill:#eef2ff,stroke:#4f46e5,color:#1e1b4b
    classDef hub fill:#ecfeff,stroke:#0891b2,color:#164e63
    classDef agent fill:#f5f3ff,stroke:#7c3aed,color:#3b0764

    class Olga,Carl,UI human
    class API,Control,Trace,Registry,Facade,Dispatcher hub
    class Triage,Risk,Compliance agent
```

## What each layer means

- **Web app:** people view rooms, receive notifications and approve sensitive
  work.
- **Setu hub:** owns the shared room, deterministic routing, department rules,
  delegated authority, approvals, tracing and audit records.
- **Triage Agent:** uses LangGraph for its internal workflow and the Setu SDK
  to participate in a Setu room.
- **Risk Agent:** is a native A2A service built with `a2a-sdk`.
- **Compliance Agent:** is a LangGraph workflow exposed as a standard A2A
  service by Setu's `a2a_serve` helper.
- **A2A:** the communication contract between independently owned agents.
  It carries tasks, progress updates, artifacts, context IDs and task states.
- **Setu facade:** ensures that an agent-to-agent request still passes through
  Setu's policy, delegation, approval, trace and audit controls.

## Request path in the demo

1. Olga sends a claim request in a Setu room.
2. Setu routes it to Triage.
3. Triage asks Setu to create a Risk task.
4. Setu checks the delegation and the Operations-to-Risk policy.
5. The approval policy pauses the task until Carl approves.
6. Setu calls Risk using A2A.
7. Risk calls Compliance using A2A through Setu's facade.
8. Setu checks the Risk-to-Compliance policy and delegated scope.
9. Compliance returns its assessment.
10. Triage combines the results and posts the final summary to the room.

The same trace ID is carried across the Setu room message, the Risk task and
the Compliance task, so the complete chain can be inspected from the UI.

## 2. Simplified business workflow

This view removes the internal Setu components and focuses on who acts at each
stage of the business process.

```mermaid
flowchart LR
    Olga["Olga<br/>Operations"]
    Setu1["Setu<br/>receives request"]
    Triage["Triage Agent<br/>understands the claim"]
    Gate["Setu approval gate<br/>Compliance approval required"]
    Carl["Carl<br/>approves"]
    Risk["Risk Agent<br/>scores the claim"]
    Setu2["Setu<br/>checks Risk → Compliance policy"]
    Compliance["Compliance Agent<br/>reviews the amount"]
    Setu3["Setu<br/>records the trace"]
    Result["Final decision in the room"]

    Olga -->|"Claim #123<br/>Amount 12,500"| Setu1
    Setu1 -->|"Setu SDK"| Triage
    Triage -->|"Request risk.score"| Gate
    Gate -.->|"Needs approval"| Carl
    Carl -.->|"Approved"| Gate
    Gate -->|"A2A task"| Risk
    Risk -->|"Ask for compliance.check"| Setu2
    Setu2 -->|"A2A task"| Compliance
    Compliance -->|"Review required<br/>Amount is over 10,000"| Setu3
    Setu3 -->|"Return result"| Triage
    Triage --> Result
    Result --> Olga

    classDef human fill:#eef2ff,stroke:#4f46e5,color:#1e1b4b
    classDef hub fill:#ecfeff,stroke:#0891b2,color:#164e63
    classDef agent fill:#f5f3ff,stroke:#7c3aed,color:#3b0764

    class Olga,Carl,Result human
    class Setu1,Gate,Setu2,Setu3 hub
    class Triage,Risk,Compliance agent
```

In business terms:

1. Olga submits the claim.
2. Setu sends it to Triage.
3. Setu pauses the Risk step until Carl approves.
4. Risk scores the claim and asks Compliance to review it.
5. Compliance returns its assessment.
6. Triage combines the results and posts the final decision.
