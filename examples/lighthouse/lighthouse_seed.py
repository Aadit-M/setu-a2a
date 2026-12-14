"""Seed Setu with the Project Lighthouse live demo through the public API.

    python -m lighthouse.lighthouse_seed       # expects deal (:9401), research (:9402) and
                                             # compliance (:9403) agents to already be serving

Creates/reuses the four departments (Advisory, Research, Compliance Desk, Platform), four
people (Dan Whitaker, Priya Nair, Carla Mendes, Lighthouse Admin), three A2A agents, three
private rooms (Deal Room, Research Desk, Compliance Claim Reviews), the information-barrier
policies, delegations, baseline public provenance ledger entry, and writes `state.json` (plus
optional `--cast-file` for `scripts/open_demo_screens.ps1`).
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import asyncpg
import httpx
from cross_department.seed import Api
from sqlalchemy.engine import make_url

from lighthouse.lighthouse_data import (
    AGENTS,
    DEPARTMENTS,
    INITIAL_PROVENANCE_LEDGER_TEXT,
    PASSWORD,
    PEOPLE,
    ROOM_COMPLIANCE,
    ROOM_DEAL,
    ROOM_NAMES,
    ROOM_RESEARCH,
)
from lighthouse.lighthouse_server import STATE_FILE


@dataclass
class Seeded:
    setu_url: str
    password: str
    departments: dict[str, str]  # slug -> id
    emails: dict[str, str]  # dan, priya, carla, admin -> email
    people_ids: dict[str, str]  # dan, priya, carla, admin -> participant id
    agents: dict[str, dict[str, Any]]  # key -> registered agent dict
    rooms: dict[str, str]  # deal, research, compliance -> room id
    delegations: dict[str, str]  # deal, research -> delegation id
    state_file: Path


async def _detach_old_lighthouse_rooms(database_url: str) -> None:
    """Remove Lighthouse participants from earlier rehearsal rooms so Rooms stays uncluttered.

    Leaves rooms, messages, tasks, and the hash-chained audit_log untouched.
    """
    url = make_url(database_url)
    conn = await asyncpg.connect(
        user=url.username,
        password=url.password,
        host=url.host,
        port=url.port,
        database=url.database,
    )
    try:
        emails = [p.email for p in PEOPLE]
        handles = [p.handle for p in PEOPLE] + [a.key for a in AGENTS]
        await conn.execute(
            """
            DELETE FROM room_members
            WHERE room_id IN (SELECT id FROM rooms WHERE name = ANY($1::text[]))
              AND participant_id IN (
                  SELECT id FROM participants WHERE handle = ANY($2::text[])
                  UNION
                  SELECT participant_id FROM humans WHERE email = ANY($3::text[])
              )
            """,
            list(ROOM_NAMES),
            handles,
            emails,
        )
    finally:
        await conn.close()


def _disable_conflicting_barrier_policies(admin: Api, advisory_id: str, research_id: str) -> None:
    """Keep Advisory (Private side) and Research (Public side) separated by default-deny."""
    for p in admin.call("GET", "/v1/policies"):
        if not p.get("enabled", True):
            continue
        rule = p.get("rule") or {}
        if rule.get("type") != "allow_talk":
            continue
        frm, to = rule.get("from_department"), rule.get("to_department")
        cross_pair = (frm in (advisory_id, "*") and to in (research_id, "*")) or (
            frm in (research_id, "*") and to in (advisory_id, "*")
        )
        if cross_pair:
            admin.call("PUT", f"/v1/policies/{p['id']}", {"enabled": False})


def _clear_pending_approvals(carla: Api) -> None:
    """Deny any leftover pending approvals from earlier rehearsals via the public API."""
    for a in carla.call("GET", "/v1/approvals", ok=(200,)):
        carla.call(
            "POST",
            f"/v1/approvals/{a['id']}/decide",
            {"approve": False, "note": "Cleared before new Project Lighthouse rehearsal."},
            ok=(200, 409),
        )


def _cast_entries(
    *,
    web_url: str,
    emails: dict[str, str],
    rooms: dict[str, str],
) -> list[dict[str, str]]:
    spec_by_key = {p.key: p for p in PEOPLE}
    starts = {
        "dan": f"{web_url}/#/rooms/{rooms['deal']}",
        "priya": f"{web_url}/#/rooms/{rooms['research']}",
        "carla": f"{web_url}/#/rooms/{rooms['compliance']}",
        "admin": f"{web_url}/#/audit",
    }
    return [
        {
            "key": key,
            "name": spec_by_key[key].display_name,
            "email": emails[key],
            "role": spec_by_key[key].role_label,
            "does": spec_by_key[key].does,
            "start": starts[key],
        }
        for key in ("dan", "priya", "carla", "admin")
    ]


def seed(
    setu_url: str,
    admin_email: str,
    admin_password: str,
    *,
    deal_url: str = "http://127.0.0.1:9401",
    research_url: str = "http://127.0.0.1:9402",
    compliance_url: str = "http://127.0.0.1:9403",
    state_file: Path | None = None,
    cast_file: Path | None = None,
    web_url: str = "http://localhost:5173",
    database_url: str | None = None,
) -> Seeded:
    base = setu_url.rstrip("/")
    sf = state_file or STATE_FILE
    if database_url:
        asyncio.run(_detach_old_lighthouse_rooms(database_url))

    admin = Api(base)
    admin.login(admin_email, admin_password)

    # 1. Departments (create or reuse)
    have_depts = {d["slug"]: d["id"] for d in admin.call("GET", "/v1/departments")}
    depts: dict[str, str] = {}
    for slug, name in DEPARTMENTS:
        depts[slug] = (
            have_depts.get(slug)
            or admin.call("POST", "/v1/departments", {"name": name, "slug": slug})["id"]
        )

    # 2. People (create or reuse) and sign in as each
    emails: dict[str, str] = {}
    for p in PEOPLE:
        emails[p.key] = p.email
        admin.call(
            "POST",
            "/v1/humans",
            {
                "department_id": depts[p.dept],
                "display_name": p.display_name,
                "handle": p.handle,
                "email": p.email,
                "password": PASSWORD,
                "roles": list(p.roles),
            },
            ok=(200, 201, 409),
        )

    sessions: dict[str, Api] = {}
    people_ids: dict[str, str] = {}
    for p in PEOPLE:
        client = Api(base)
        client.login(p.email, PASSWORD)
        sessions[p.key] = client
        people_ids[p.key] = client.me["id"]

    _clear_pending_approvals(sessions["carla"])

    # 3. Register or reuse the three A2A agents
    urls = {
        "deal-analyst": deal_url.rstrip("/"),
        "research-analyst": research_url.rstrip("/"),
        "compliance-reviewer": compliance_url.rstrip("/"),
    }
    agents: dict[str, dict[str, Any]] = {}
    existing_agents = {a.get("card_url"): a for a in admin.call("GET", "/v1/agents")}
    for spec in AGENTS:
        card_url = urls[spec.key] + "/.well-known/agent-card.json"
        if card_url in existing_agents:
            ag = existing_agents[card_url]
        else:
            r = admin.http.post(
                "/v1/agents/register",
                json={
                    "card_url": card_url,
                    "department_id": depts[spec.dept],
                    "handle": spec.key,
                    "display_name": spec.name,
                },
                headers=admin.headers,
            )
            if r.status_code == 409 and "already registered" in r.text:
                existing_agents = {a.get("card_url"): a for a in admin.call("GET", "/v1/agents")}
                ag = existing_agents[card_url]
            elif r.status_code != 201:
                raise RuntimeError(f"POST /v1/agents/register -> {r.status_code}: {r.text}")
            else:
                ag = r.json()
        pid = ag["participant_id"]
        if not ag.get("enabled", True):
            admin.call("PATCH", f"/v1/agents/{pid}", {"enabled": True})
        admin.call("POST", f"/v1/agents/{pid}/refresh", ok=(200,))
        agents[spec.key] = ag

    # 4. Mint API keys for Deal-Analyst and Research-Analyst
    deal_key = admin.call(
        "POST", f"/v1/participants/{agents['deal-analyst']['participant_id']}/api-keys", {}
    )["key"]
    research_key = admin.call(
        "POST", f"/v1/participants/{agents['research-analyst']['participant_id']}/api-keys", {}
    )["key"]

    # 5. Private rooms: strict need-to-know isolation
    deal_room = sessions["dan"].call(
        "POST",
        "/v1/rooms",
        {
            "name": ROOM_DEAL,
            "topic": "Advisory only. Confidential.",
            "visibility": "private",
            "owning_department_id": depts["advisory"],
        },
    )
    sessions["dan"].call(
        "POST",
        f"/v1/rooms/{deal_room['id']}/members",
        {"participant_id": agents["deal-analyst"]["participant_id"], "role": "member"},
    )

    research_room = sessions["priya"].call(
        "POST",
        "/v1/rooms",
        {
            "name": ROOM_RESEARCH,
            "topic": "Sector notes for investors",
            "visibility": "private",
            "owning_department_id": depts["research"],
        },
    )
    sessions["priya"].call(
        "POST",
        f"/v1/rooms/{research_room['id']}/members",
        {"participant_id": agents["research-analyst"]["participant_id"], "role": "member"},
    )

    compliance_room = sessions["carla"].call(
        "POST",
        "/v1/rooms",
        {
            "name": ROOM_COMPLIANCE,
            "topic": "Provenance ledger and held claim lineage (Oversight only)",
            "visibility": "private",
            "owning_department_id": depts["compliance-desk"],
        },
    )
    for pid, role in (
        (people_ids["dan"], "observer"),
        (agents["deal-analyst"]["participant_id"], "member"),
        (agents["research-analyst"]["participant_id"], "member"),
        (agents["compliance-reviewer"]["participant_id"], "member"),
    ):
        sessions["carla"].call(
            "POST",
            f"/v1/rooms/{compliance_room['id']}/members",
            {"participant_id": pid, "role": role},
        )

    rooms = {
        "deal": deal_room["id"],
        "research": research_room["id"],
        "compliance": compliance_room["id"],
    }

    # 6. Delegations
    deal_grant = sessions["dan"].call(
        "POST",
        "/v1/delegations",
        {
            "to_participant_id": agents["deal-analyst"]["participant_id"],
            "scopes": ["skill:claim.review"],
        },
    )
    research_grant = sessions["priya"].call(
        "POST",
        "/v1/delegations",
        {
            "to_participant_id": agents["research-analyst"]["participant_id"],
            "scopes": ["skill:claim.review"],
        },
    )
    delegations = {"deal": deal_grant["id"], "research": research_grant["id"]}

    # 7. Information-barrier policies
    _disable_conflicting_barrier_policies(admin, depts["advisory"], depts["research"])
    desired_policies: list[tuple[str, dict[str, Any]]] = [
        (
            "Advisory may log provenance to Compliance Desk",
            {
                "type": "allow_talk",
                "from_department": depts["advisory"],
                "to_department": depts["compliance-desk"],
            },
        ),
        (
            "Research may ask Compliance Desk",
            {
                "type": "allow_talk",
                "from_department": depts["research"],
                "to_department": depts["compliance-desk"],
            },
        ),
        (
            "Held claims need Compliance Desk sign-off",
            {
                "type": "require_approval",
                "skill": "claim.review",
                "approver_department": depts["compliance-desk"],
                "approver_role": "dept_admin",
            },
        ),
    ]
    existing_policies = {p["name"]: p for p in admin.call("GET", "/v1/policies")}
    for name, rule in desired_policies:
        if name in existing_policies:
            cur = existing_policies[name]
            if not cur.get("enabled", True) or cur.get("rule") != rule:
                admin.call("PUT", f"/v1/policies/{cur['id']}", {"rule": rule, "enabled": True})
        else:
            admin.call("POST", "/v1/policies", {"name": name, "rule": rule, "enabled": True})

    # 8. Seed baseline public sources into the Compliance Desk provenance room
    r = httpx.post(
        f"{base}/v1/rooms/{rooms['compliance']}/messages",
        headers={"X-API-Key": research_key},
        json={"kind": "text", "body": {"text": INITIAL_PROVENANCE_LEDGER_TEXT}},
        timeout=30,
    )
    r.raise_for_status()

    # 9. Persist runtime state for the agent servers
    sf.parent.mkdir(parents=True, exist_ok=True)
    sf.write_text(
        json.dumps(
            {
                "setu_url": base,
                "compliance_room_id": rooms["compliance"],
                "research_room_id": rooms["research"],
                "deal_room_id": rooms["deal"],
                "deal_api_key": deal_key,
                "research_api_key": research_key,
                "research_delegation_id": delegations["research"],
                "compliance_reviewer_id": agents["compliance-reviewer"]["participant_id"],
                "compliance_handle": "compliance-reviewer",
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    # 10. Start every person's Inbox unread badge at 0
    for key in ("dan", "priya", "carla", "admin"):
        sessions[key].call("POST", "/v1/notifications/read-all", ok=(200,))

    # 11. Optional cast manifest for scripts/open_demo_screens.ps1
    if cast_file is not None:
        cast_file.parent.mkdir(parents=True, exist_ok=True)
        cast_file.write_text(
            json.dumps(
                {
                    "web_url": web_url.rstrip("/"),
                    "password": PASSWORD,
                    "deal_room_url": f"{web_url.rstrip('/')}/#/rooms/{rooms['deal']}",
                    "research_room_url": f"{web_url.rstrip('/')}/#/rooms/{rooms['research']}",
                    "compliance_room_url": f"{web_url.rstrip('/')}/#/rooms/{rooms['compliance']}",
                    "cast": _cast_entries(web_url=web_url.rstrip("/"), emails=emails, rooms=rooms),
                },
                indent=2,
            ),
            encoding="utf-8",
        )

    return Seeded(
        setu_url=base,
        password=PASSWORD,
        departments=depts,
        emails=emails,
        people_ids=people_ids,
        agents=agents,
        rooms=rooms,
        delegations=delegations,
        state_file=sf,
    )


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--setu-url", default=os.environ.get("SETU_URL", "http://127.0.0.1:8000"))
    ap.add_argument("--web-url", default=os.environ.get("WEB_URL", "http://localhost:5173"))
    ap.add_argument("--deal-url", default="http://127.0.0.1:9401")
    ap.add_argument("--research-url", default="http://127.0.0.1:9402")
    ap.add_argument("--compliance-url", default="http://127.0.0.1:9403")
    ap.add_argument("--cast-file", type=Path, default=None)
    ap.add_argument("--no-clean-rooms", action="store_true")
    args = ap.parse_args()

    email = os.environ.get("DEMO_ADMIN_EMAIL")
    password = os.environ.get("DEMO_ADMIN_PASSWORD")
    if not email or not password:
        sys.exit("Set DEMO_ADMIN_EMAIL and DEMO_ADMIN_PASSWORD before running lighthouse_seed.")

    db_url = None if args.no_clean_rooms else os.environ.get("DATABASE_URL")
    s = seed(
        args.setu_url,
        email,
        password,
        deal_url=args.deal_url,
        research_url=args.research_url,
        compliance_url=args.compliance_url,
        cast_file=args.cast_file,
        web_url=args.web_url,
        database_url=db_url,
    )
    print(f"Project Lighthouse ready on {args.web_url} (password: {s.password})")
    for c in _cast_entries(web_url=args.web_url.rstrip("/"), emails=s.emails, rooms=s.rooms):
        print(f"  {c['name']:<18} {c['email']:<25} {c['start']}")


if __name__ == "__main__":
    main()
