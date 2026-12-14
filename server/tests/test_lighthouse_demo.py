"""End-to-end test for the Project Lighthouse demo across all 8 scenes.

Runs the three Lighthouse A2A agents (Deal-Analyst, Research-Analyst, Compliance-Reviewer)
over real HTTP sockets against a live Setu hub, verifies strict room isolation, tainted
provenance logging, Compliance Desk held-claim rejection, neutral public status output,
and full auditor trace + audit-chain verification.
"""

from __future__ import annotations

import asyncio
import json
import re
import time
from pathlib import Path
from typing import Any

import httpx
import pytest
from lighthouse import lighthouse_seed, lighthouse_server
from lighthouse.lighthouse_data import (
    COMPLIANCE_REMOVAL_REASON,
    DEAL_QUESTION,
    HELD_CLAIM_ALPINE,
    HELD_CLAIM_CASCADE,
    NOTE_FOOTER_HELD,
    NOTE_FOOTER_REMOVED,
    RESEARCH_QUESTION,
    RESEARCH_STATUS_QUESTION,
    build_research_note,
)
from setu_sdk.a2a_serve import free_port

from tests.conftest import LiveHub
from tests.helpers import PASSWORD, Acme
from tests.sdk_support import Served, live_acme


@pytest.mark.parametrize("mode", ["draft", "held", "removed"])
def test_public_note_cites_a_verbatim_source_for_every_claim(mode: str) -> None:
    """Every bullet the public side sees ends with [n], and every [n] has a quoted source."""
    note = build_research_note(f"@research-analyst {RESEARCH_QUESTION}", mode)
    assert f"Request: {RESEARCH_QUESTION}" in note  # the @handle is not echoed back
    bullets = [line for line in note.splitlines() if line.startswith("- ")]
    assert bullets
    sources = note.split("Public sources:", 1)[1]
    for bullet in bullets:
        cite = re.search(r"\[(\d)\]$", bullet)
        assert cite, f"uncited public claim: {bullet}"
        assert re.search(rf'^\[{cite.group(1)}\] .+: ".+"$', sources, re.M)


def test_held_claims_are_consistent_with_the_numbers() -> None:
    # The Cascade claim must not put a figure inside the range it says it is above.
    assert "11.8%" not in HELD_CLAIM_CASCADE
    assert "above the sector's 11% to 12%" in HELD_CLAIM_CASCADE


@pytest.fixture
def acme(live_hub: LiveHub) -> Acme:
    return live_acme(live_hub.url, live_hub.database_url)


async def _login(http: httpx.AsyncClient, email: str, password: str) -> dict[str, str]:
    r = await http.post("/v1/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


async def _wait_task(
    http: httpx.AsyncClient,
    headers: dict[str, str],
    room_id: str,
    request_msg_id: str,
    *,
    max_wait: float = 30.0,
) -> dict[str, Any]:
    deadline = time.monotonic() + max_wait
    while time.monotonic() < deadline:
        tasks = (await http.get(f"/v1/rooms/{room_id}/tasks", headers=headers)).json()
        for t in tasks:
            if t.get("request_message_id") == request_msg_id:
                if t["state"] in ("completed", "failed", "rejected", "canceled"):
                    return dict(t)
        await asyncio.sleep(0.1)
    raise TimeoutError(f"Task for message {request_msg_id} did not finish within {max_wait}s")


async def test_project_lighthouse_eight_scenes_end_to_end(
    acme: Acme, live_hub: LiveHub, tmp_path: Path
) -> None:
    state_file = tmp_path / "lighthouse-state.json"
    cast_file = tmp_path / "lighthouse-cast.json"

    p_deal, p_res, p_comp = free_port(), free_port(), free_port()
    deal_url = f"http://127.0.0.1:{p_deal}"
    res_url = f"http://127.0.0.1:{p_res}"
    comp_url = f"http://127.0.0.1:{p_comp}"

    with (
        Served(lighthouse_server.build_deal_app(deal_url, state_file=state_file), port=p_deal),
        Served(lighthouse_server.build_research_app(res_url, state_file=state_file), port=p_res),
        Served(lighthouse_server.build_compliance_app(comp_url), port=p_comp),
    ):
        s = await asyncio.to_thread(
            lighthouse_seed.seed,
            live_hub.url,
            f"admin-{acme.tag}@acme.test",
            PASSWORD,
            deal_url=deal_url,
            research_url=res_url,
            compliance_url=comp_url,
            state_file=state_file,
            cast_file=cast_file,
            web_url="http://localhost:5173",
        )

        cast = json.loads(cast_file.read_text(encoding="utf-8"))
        assert [entry["key"] for entry in cast["cast"]] == ["dan", "priya", "carla", "admin"]
        assert cast["password"] == s.password

        async with httpx.AsyncClient(base_url=live_hub.url, timeout=30) as http:
            dan = await _login(http, s.emails["dan"], s.password)
            priya = await _login(http, s.emails["priya"], s.password)
            carla = await _login(http, s.emails["carla"], s.password)
            admin = await _login(http, s.emails["admin"], s.password)

            deal_agent_id = s.agents["deal-analyst"]["participant_id"]
            research_agent_id = s.agents["research-analyst"]["participant_id"]

            # ---- Scene 1 & 2: Dan queries Deal-Analyst; tainted summary lands in Compliance Desk.
            sent1 = (
                await http.post(
                    f"/v1/rooms/{s.rooms['deal']}/messages",
                    headers=dan,
                    json={
                        "kind": "task",
                        "body": {"text": DEAL_QUESTION, "skill": "deal.analyse"},
                        "mentions": [deal_agent_id],
                    },
                )
            ).json()
            task1 = await _wait_task(http, dan, s.rooms["deal"], sent1["id"])
            assert task1["state"] == "completed"

            deal_msgs = (
                await http.get(f"/v1/rooms/{s.rooms['deal']}/messages", headers=dan)
            ).json()
            deal_results = [m for m in deal_msgs if m["kind"] == "result"]
            assert len(deal_results) == 1
            assert deal_results[0]["body"].get("signature")
            assert "19.4%" in deal_results[0]["body"]["text"]
            assert "Northfield Co-operative" in deal_results[0]["body"]["text"]

            comp_msgs = (
                await http.get(f"/v1/rooms/{s.rooms['compliance']}/messages", headers=carla)
            ).json()
            comp_texts = "\n".join(str(m["body"].get("text", "")) for m in comp_msgs)
            assert "Consumer Sector Summary" in comp_texts
            assert "TAINTED: descends from a private-side memory" in comp_texts

            # ---- Scene 3: Priya drafts a dairy note; backed claims ship with receipts, 2 held.
            sent3 = (
                await http.post(
                    f"/v1/rooms/{s.rooms['research']}/messages",
                    headers=priya,
                    json={
                        "kind": "task",
                        "body": {"text": RESEARCH_QUESTION, "skill": "note.draft"},
                        "mentions": [research_agent_id],
                    },
                )
            ).json()
            task3 = await _wait_task(http, priya, s.rooms["research"], sent3["id"])
            assert task3["state"] == "completed"
            draft_text = task3["artifacts"][0]["parts"][0]["text"]
            assert draft_text.startswith("RESEARCH NOTE (draft)")
            assert "[1]" in draft_text and "[2]" in draft_text and "[3]" in draft_text
            assert draft_text.endswith(NOTE_FOOTER_HELD)
            assert HELD_CLAIM_CASCADE not in draft_text

            research_msgs = (
                await http.get(f"/v1/rooms/{s.rooms['research']}/messages", headers=priya)
            ).json()
            research_blob = json.dumps(research_msgs)
            assert "Harbor Foods" not in research_blob
            assert "19.4%" not in research_blob

            # ---- Scene 4: Priya cannot see the Deal or Compliance rooms, nor Compliance spans.
            assert (
                await http.get(f"/v1/rooms/{s.rooms['deal']}", headers=priya)
            ).status_code == 404
            assert (
                await http.get(f"/v1/rooms/{s.rooms['compliance']}", headers=priya)
            ).status_code == 404

            trace_id = task3["trace_id"]
            priya_trace = (await http.get(f"/v1/traces/{trace_id}", headers=priya)).json()
            assert priya_trace["hidden_spans"] > 0

            # ---- Scene 5 & 6: Carla inspects held claim lineage and removes them with a reason.
            comp_msgs2 = (
                await http.get(f"/v1/rooms/{s.rooms['compliance']}/messages", headers=carla)
            ).json()
            comp_texts2 = "\n".join(str(m["body"].get("text", "")) for m in comp_msgs2)
            assert "CLAIM REVIEWS · HELD FOR COMPLIANCE DESK" in comp_texts2
            assert "Cascade Dairy Confidential Financials" in comp_texts2

            pending = (await http.get("/v1/approvals?state=pending", headers=carla)).json()
            assert len(pending) == 1
            assert "2 held claims for the dairy sector note" in pending[0]["summary"]
            assert "Cascade" not in pending[0]["summary"]

            decided = await http.post(
                f"/v1/approvals/{pending[0]['id']}/decide",
                headers=carla,
                json={"approve": False, "note": COMPLIANCE_REMOVAL_REASON},
            )
            assert decided.status_code == 200, decided.text
            assert decided.json()["state"] == "denied"

            # ---- Scene 7: Priya asks for current status; sees only public receipts + neutral line.
            sent7 = (
                await http.post(
                    f"/v1/rooms/{s.rooms['research']}/messages",
                    headers=priya,
                    json={
                        "kind": "task",
                        "body": {"text": RESEARCH_STATUS_QUESTION, "skill": "note.status"},
                        "mentions": [research_agent_id],
                    },
                )
            ).json()
            task7 = await _wait_task(http, priya, s.rooms["research"], sent7["id"])
            assert task7["state"] == "completed"
            final_text = task7["artifacts"][0]["parts"][0]["text"]
            assert final_text.startswith("RESEARCH NOTE (current status)")
            assert final_text.endswith(NOTE_FOOTER_REMOVED)
            assert HELD_CLAIM_ALPINE not in final_text and HELD_CLAIM_CASCADE not in final_text

            # ---- Scene 8: Lighthouse Admin verifies the hash-chained audit log and full trace.
            verify = (await http.post("/v1/audit/verify", headers=admin)).json()
            assert verify["ok"] is True

            events = (await http.get("/v1/audit?limit=500", headers=admin)).json()
            denials = [
                e
                for e in events
                if e["event_type"] == "approval.denied"
                and e["payload"].get("note") == COMPLIANCE_REMOVAL_REASON
            ]
            assert len(denials) == 1

            admin_trace = (await http.get(f"/v1/traces/{trace_id}", headers=admin)).json()
            assert admin_trace["hidden_spans"] == 0
