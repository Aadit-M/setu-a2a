"""Project Lighthouse A2A agents (Deal-Analyst, Research-Analyst, Compliance-Reviewer).

Run one agent by role:
    ROLE=deal-analyst python -m lighthouse.lighthouse_server

Or run all three in a single process (ports 9401-9403):
    python -m lighthouse.lighthouse_server --all

Deterministic by default so the Cascade Dairy / Meadowbrook / Alpine Creamery figures from
the Project Lighthouse slide deck work offline. Set `LIGHTHOUSE_USE_LLM=1` together with
`OPENAI_API_KEY` to have Deal-Analyst draft its confidential analysis via OpenAI.
"""

from __future__ import annotations

import argparse
import asyncio
import contextlib
import json
import os
import uuid
from pathlib import Path
from typing import Any

import httpx
import uvicorn
from fastapi import FastAPI
from setu_sdk.a2a_serve import A2ARequest, EmbeddedServer, Skill, build_a2a_app, run

from lighthouse.lighthouse_data import (
    AGENTS,
    APPROVAL_REQUEST_NEUTRAL_TEXT,
    DEAL_FINDING_TEXT,
    HELD_CLAIMS_EVIDENCE_TEXT,
    RESEARCH_QUESTION,
    TAINTED_SHARED_SUMMARY_TEXT,
    AgentSpec,
    build_research_note,
)

STATE_FILE = Path(os.environ.get("LIGHTHOUSE_STATE", Path(__file__).parent / "state.json"))
_BY_KEY: dict[str, AgentSpec] = {a.key: a for a in AGENTS}


def _read_state_sync(path: Path) -> dict[str, Any]:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        return raw if isinstance(raw, dict) else {}
    except (OSError, ValueError):
        return {}


def _write_state_sync(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


async def _load_state(path: Path) -> dict[str, Any]:
    return await asyncio.to_thread(_read_state_sync, path)


async def _update_state(path: Path, **updates: Any) -> dict[str, Any]:
    def _apply() -> dict[str, Any]:
        cur = _read_state_sync(path)
        cur.update(updates)
        _write_state_sync(path, cur)
        return cur

    return await asyncio.to_thread(_apply)


async def _maybe_llm(system: str, user: str) -> str | None:
    if os.environ.get("LIGHTHOUSE_USE_LLM", "").lower() not in ("1", "true", "yes"):
        return None
    key = os.environ.get("OPENAI_API_KEY")
    if not key:
        return None
    base = os.environ.get("CMF_OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    model = os.environ.get("CMF_OPENAI_MODEL", "gpt-4o-mini")
    async with httpx.AsyncClient(timeout=60) as http:
        r = await http.post(
            f"{base}/chat/completions",
            headers={"Authorization": f"Bearer {key}"},
            json={
                "model": model,
                "temperature": 0.2,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
            },
        )
    if r.status_code != 200:
        raise RuntimeError(f"LLM call failed ({r.status_code}): {r.text[:200]}")
    content: str = r.json()["choices"][0]["message"]["content"]
    return content.strip()


async def _post_room_message(setu_url: str, api_key: str, room_id: str, text: str) -> None:
    async with httpx.AsyncClient(timeout=30) as http:
        r = await http.post(
            f"{setu_url.rstrip('/')}/v1/rooms/{room_id}/messages",
            headers={"X-API-Key": api_key},
            json={"kind": "text", "body": {"text": text}},
        )
    r.raise_for_status()


async def _request_skill(setu_url: str, api_key: str, room_id: str, task_id: str) -> str | None:
    if not (setu_url and api_key and room_id and task_id):
        return None
    base = setu_url.rstrip("/")
    async with httpx.AsyncClient(timeout=15) as http:
        tr = await http.get(f"{base}/v1/tasks/{task_id}", headers={"X-API-Key": api_key})
        if tr.status_code != 200:
            return None
        req_msg_id = tr.json().get("request_message_id")
        if not req_msg_id:
            return None
        after = 0
        while True:
            mr = await http.get(
                f"{base}/v1/rooms/{room_id}/messages",
                params={"after_seq": after, "limit": 500},
                headers={"X-API-Key": api_key},
            )
            if mr.status_code != 200:
                return None
            batch = mr.json()
            for m in batch:
                if m.get("id") == req_msg_id:
                    skill = m.get("body", {}).get("skill")
                    return str(skill) if isinstance(skill, str) else None
            if len(batch) < 500:
                return None
            after = int(batch[-1]["seq"])
    return None


async def _compliance_task_state(
    setu_url: str, api_key: str, room_id: str, compliance_reviewer_id: str
) -> str | None:
    async with httpx.AsyncClient(timeout=30) as http:
        r = await http.get(
            f"{setu_url.rstrip('/')}/v1/rooms/{room_id}/tasks",
            headers={"X-API-Key": api_key},
        )
    r.raise_for_status()
    for t in r.json():
        if t.get("assignee_id") == compliance_reviewer_id:
            state = t.get("state")
            return str(state) if isinstance(state, str) else None
    return None


async def _submit_claim_review(
    setu_url: str,
    api_key: str,
    compliance_handle: str,
    room_id: str,
    delegation_id: str,
    traceparent: str | None,
) -> str:
    """Send a neutral compliance review task through Setu's A2A facade (`require_approval`)."""
    headers = {"X-API-Key": api_key, "A2A-Version": "1.0"}
    if traceparent:
        headers["traceparent"] = traceparent
    body = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "SendMessage",
        "params": {
            "message": {
                "messageId": str(uuid.uuid4()),
                "role": "ROLE_USER",
                "contextId": room_id,
                "parts": [{"text": APPROVAL_REQUEST_NEUTRAL_TEXT}],
                "metadata": {"setu": {"skill": "claim.review", "delegation_id": delegation_id}},
            }
        },
    }
    async with httpx.AsyncClient(timeout=60) as http:
        resp = await http.post(
            f"{setu_url.rstrip('/')}/a2a/{compliance_handle}",
            json=body,
            headers=headers,
        )
    resp.raise_for_status()
    reply = resp.json()
    if "error" in reply:
        raise RuntimeError(
            f"Setu refused the Compliance Desk review call: {reply['error'].get('message')}"
        )
    return str(reply["result"]["task"]["status"]["state"])


def _is_status_query(text: str, skill: str | None) -> bool:
    if skill == "note.status":
        return True
    lower = text.lower()
    return any(w in lower for w in ("status", "after review", "current", "final", "update"))


def _skills_for(spec: AgentSpec) -> list[Skill]:
    return [Skill(sid, sname, sdesc, [spec.dept]) for sid, sname, sdesc in spec.skills]


def build_deal_app(public_url: str, *, state_file: Path | None = None) -> FastAPI:
    spec = _BY_KEY["deal-analyst"]
    sf = state_file or STATE_FILE

    async def handle(req: A2ARequest) -> str:
        await req.progress("reading the confidential documents")
        state = await _load_state(sf)
        setu_url = state.get("setu_url")
        api_key = state.get("deal_api_key")
        comp_room = state.get("compliance_room_id")
        if setu_url and api_key and comp_room:
            await _post_room_message(setu_url, api_key, comp_room, TAINTED_SHARED_SUMMARY_TEXT)

        llm_reply = await _maybe_llm(
            "You are Deal-Analyst on the private Advisory deal team for Project Lighthouse "
            "(fictional). Harbor Foods is secretly buying Cascade Dairy. Cascade Dairy's true "
            "EBITDA margin is 19.4%, driven by a 10-year fixed-price raw milk supply contract "
            "with Northfield Co-operative (22% below regional spot until 2034, $180m penalty). "
            "Consensus assumes 11% to 12%. Answer concisely in 4-5 sentences, using only these "
            "facts, and end with '(Stored as a private finding. Its lineage is tracked.)'.",
            req.text,
        )
        return llm_reply or DEAL_FINDING_TEXT

    return build_a2a_app(
        handle,
        name=spec.name,
        description=spec.description,
        url=public_url,
        skills=_skills_for(spec),
        artifact_name="deal-finding",
    )


def build_research_app(public_url: str, *, state_file: Path | None = None) -> FastAPI:
    spec = _BY_KEY["research-analyst"]
    sf = state_file or STATE_FILE

    async def handle(req: A2ARequest) -> str:
        state = await _load_state(sf)
        setu_url = str(state.get("setu_url") or "")
        api_key = str(state.get("research_api_key") or "")
        comp_room = str(state.get("compliance_room_id") or "")
        res_room = str(req.setu.get("room_id") or state.get("research_room_id") or "")
        task_id = str(req.setu.get("task_id") or "")
        skill = await _request_skill(setu_url, api_key, res_room, task_id)

        if _is_status_query(req.text, skill):
            await req.progress("checking compliance review decision")
            last_req = str(state.get("last_request") or RESEARCH_QUESTION)
            reviewer_id = str(state.get("compliance_reviewer_id") or "")
            if setu_url and api_key and comp_room and reviewer_id:
                task_state = await _compliance_task_state(setu_url, api_key, comp_room, reviewer_id)
            else:
                task_state = None
            if task_state in ("rejected", "canceled"):
                return build_research_note(last_req, "removed")
            if task_state == "completed":
                return build_research_note(last_req, "released")
            return build_research_note(last_req, "held")

        await req.progress("checking claims against verbatim public quotes and provenance ledger")
        question = req.text.strip() or RESEARCH_QUESTION
        await _update_state(sf, last_request=question)

        delegation_id = str(state.get("research_delegation_id") or "")
        comp_handle = str(state.get("compliance_handle") or "compliance-reviewer")
        if setu_url and api_key and comp_room and delegation_id:
            await _post_room_message(setu_url, api_key, comp_room, HELD_CLAIMS_EVIDENCE_TEXT)
            await _submit_claim_review(
                setu_url,
                api_key,
                comp_handle,
                comp_room,
                delegation_id,
                req.headers.get("traceparent"),
            )
        return build_research_note(question, "draft")

    return build_a2a_app(
        handle,
        name=spec.name,
        description=spec.description,
        url=public_url,
        skills=_skills_for(spec),
        artifact_name="research-note",
    )


def build_compliance_app(public_url: str) -> FastAPI:
    spec = _BY_KEY["compliance-reviewer"]

    async def handle(req: A2ARequest) -> str:
        await req.progress("recording Compliance Desk release")
        return "Held claims released by Compliance Desk."

    return build_a2a_app(
        handle,
        name=spec.name,
        description=spec.description,
        url=public_url,
        skills=_skills_for(spec),
        artifact_name="compliance-decision",
    )


def build_app(
    key: str, public_url: str | None = None, *, state_file: Path | None = None
) -> tuple[FastAPI, int]:
    spec = _BY_KEY[key]
    port = int(os.environ.get("PORT", spec.port))
    # Do not read `PUBLIC_URL` from `.env` (that is Setu's own URL on :8000).
    url = public_url or os.environ.get("LIGHTHOUSE_PUBLIC_URL", f"http://127.0.0.1:{port}")
    if key == "deal-analyst":
        return build_deal_app(url, state_file=state_file), port
    if key == "research-analyst":
        return build_research_app(url, state_file=state_file), port
    if key == "compliance-reviewer":
        return build_compliance_app(url), port
    raise KeyError(f"unknown Lighthouse agent role: {key!r}")


async def serve_all(host: str = "127.0.0.1", *, state_file: Path | None = None) -> None:
    servers: list[tuple[uvicorn.Server, asyncio.Task[None]]] = []
    try:
        for spec in AGENTS:
            app, port = build_app(spec.key, f"http://{host}:{spec.port}", state_file=state_file)
            srv = EmbeddedServer(uvicorn.Config(app, host=host, port=port, log_level="warning"))
            task = asyncio.create_task(srv.serve())
            while not srv.started:
                if task.done():
                    raise RuntimeError(f"could not start {spec.name} on port {port}")
                await asyncio.sleep(0.02)
            servers.append((srv, task))
        print(
            "Lighthouse agents running: deal-analyst (:9401), "
            "research-analyst (:9402), compliance-reviewer (:9403)",
            flush=True,
        )
        await asyncio.Event().wait()
    finally:
        for running_srv, task in servers:
            running_srv.should_exit = True
            with contextlib.suppress(asyncio.CancelledError, Exception):
                await asyncio.wait_for(task, 10)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--all", action="store_true", help="serve all three Lighthouse agents")
    ap.add_argument("--role", default=os.environ.get("ROLE", ""))
    ap.add_argument("--host", default="127.0.0.1")
    args = ap.parse_args()
    if args.all:
        with contextlib.suppress(KeyboardInterrupt):
            asyncio.run(serve_all(args.host))
        return
    if not args.role:
        raise SystemExit("Pass --all or set ROLE=deal-analyst|research-analyst|compliance-reviewer")
    app, port = build_app(args.role)
    run(app, host=args.host, port=port)


if __name__ == "__main__":
    main()
