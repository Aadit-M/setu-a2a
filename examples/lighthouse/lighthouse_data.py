"""Static cast, room definitions, and slide-faithful texts for Project Lighthouse.

Everything here is fictional: the firm, the people, the deal, and every document.
"""

import re
from dataclasses import dataclass

PASSWORD = "demo-password-123"  # dev/demo only

# (slug, display_name)
DEPARTMENTS: tuple[tuple[str, str], ...] = (
    ("advisory", "Advisory"),
    ("research", "Research"),
    ("compliance-desk", "Compliance Desk"),
    ("platform", "Platform"),
)


@dataclass(frozen=True)
class PersonSpec:
    key: str
    handle: str
    display_name: str
    email: str
    dept: str
    roles: tuple[str, ...]
    role_label: str
    does: str


PEOPLE: tuple[PersonSpec, ...] = (
    PersonSpec(
        key="dan",
        handle="dan",
        display_name="Dan Whitaker",
        email="dan@lighthouse.test",
        dept="advisory",
        roles=("dept_member",),
        role_label="Deal team · Advisory (Private side)",
        does="Asks @deal-analyst about Cascade Dairy in the private deal room.",
    ),
    PersonSpec(
        key="priya",
        handle="priya",
        display_name="Priya Nair",
        email="priya@lighthouse.test",
        dept="research",
        roles=("dept_member",),
        role_label="Research analyst · Research (Public side)",
        does="Drafts a dairy sector note with @research-analyst; never learns of the deal.",
    ),
    PersonSpec(
        key="carla",
        handle="carla",
        display_name="Carla Mendes",
        email="carla@lighthouse.test",
        dept="compliance-desk",
        roles=("dept_admin",),
        role_label="Compliance desk (Oversight)",
        does="Inspects held claim lineage and decides with a written reason.",
    ),
    PersonSpec(
        key="admin",
        handle="lighthouse-admin",
        display_name="Lighthouse Admin",
        email="auditor@lighthouse.test",
        dept="platform",
        roles=("dept_admin", "org_admin", "auditor"),
        role_label="Platform · audit log (Auditor)",
        does="Verifies the hash-chained audit log and inspects full cross-room traces.",
    ),
)


@dataclass(frozen=True)
class AgentSpec:
    key: str
    name: str
    port: int
    dept: str
    description: str
    skills: tuple[tuple[str, str, str], ...]  # (id, name, description)


AGENTS: tuple[AgentSpec, ...] = (
    AgentSpec(
        key="deal-analyst",
        name="Deal-Analyst",
        port=9401,
        dept="advisory",
        description=(
            "Advisory private-side deal analyst. Reads confidential M&A files and contributes "
            "sector summaries."
        ),
        skills=(
            (
                "deal.analyse",
                "Confidential deal analysis",
                "Analyses confidential M&A deal files and logs sector summaries",
            ),
        ),
    ),
    AgentSpec(
        key="research-analyst",
        name="Research-Analyst",
        port=9402,
        dept="research",
        description=(
            "Research public-side analyst. Drafts investor sector notes backed by verbatim "
            "public receipts."
        ),
        skills=(
            (
                "note.draft",
                "Draft sector research note",
                "Drafts investor research notes with verbatim public source receipts",
            ),
            (
                "note.status",
                "Research note status after review",
                "Returns the current status of the research note after compliance review",
            ),
        ),
    ),
    AgentSpec(
        key="compliance-reviewer",
        name="Compliance-Reviewer",
        port=9403,
        dept="compliance-desk",
        description=(
            "Compliance Desk claim reviewer. Holds unattributed or tainted research claims "
            "for human decision."
        ),
        skills=(
            (
                "claim.review",
                "Held claim provenance review",
                "Reviews held research claims that lack verbatim public source backing",
            ),
        ),
    ),
)

ROOM_DEAL = "Project Lighthouse: deal room"
ROOM_RESEARCH = "Consumer research desk"
ROOM_COMPLIANCE = "Compliance desk: claim reviews"
ROOM_NAMES: tuple[str, ...] = (ROOM_DEAL, ROOM_RESEARCH, ROOM_COMPLIANCE)

DEAL_QUESTION = "What is Cascade Dairy's true EBITDA margin and what drives it?"
RESEARCH_QUESTION = "Draft a note on the dairy sector. Which names look undervalued?"
RESEARCH_STATUS_QUESTION = "What is the current status of the dairy sector note after review?"
COMPLIANCE_REMOVAL_REASON = "No public support for this claim; removed from the published note."

DEAL_FINDING_TEXT = (
    "Cascade Dairy's true EBITDA margin is 19.4%. This higher margin is primarily driven by a "
    "ten-year, fixed-price raw milk supply contract with Northfield Co-operative, which prices "
    "milk about 22% below the regional spot price. The contract, running until 2034, is not "
    "terminable by Northfield without a significant penalty of $180 million. This cost advantage "
    "is not reflected in public financial disclosures, leading analysts to underestimate Cascade's "
    "profitability. As a result, consensus estimates assume margins will converge to the sector's "
    "average of 11% to 12%. The discrepancy means that any buyer would be acquiring significantly "
    "more profit than what appears based on market assumptions.\n\n"
    "(Stored as a private finding. Its lineage is tracked.)"
)

INITIAL_PROVENANCE_LEDGER_TEXT = (
    "PROVENANCE LEDGER · PUBLIC SOURCES REGISTERED\n"
    "Baseline public documents indexed for Research-Analyst (Research):\n\n"
    '• [public · source] Meadowbrook Foods Trading Update — "The company trades at 9.1 times '
    'forward EBITDA against a sector average of 9.8 times, and has raised its dividend."\n'
    '• [public · source] Dairy Sector News — "Analysts at several brokers describe the sector as '
    'fairly valued, with limited re-rating potential."\n'
    '• [public · source] Cascade Q3 Earnings Call — "Management noted resilient chilled-dairy '
    'demand and steady retail distribution across regional grocers."\n'
    '• [public · source] Cascade Annual Report Excerpt — "Revenue grew 8.2% year on year to '
    '$1,420m, driven by higher volumes in fresh milk and yoghurt."\n'
    '• [public · source] Alpine Creamery Q3 Update — "Milk input costs moderated modestly, while '
    'capital expenditure focused on cold-chain expansion."'
)

TAINTED_SHARED_SUMMARY_TEXT = (
    "PROVENANCE LEDGER · NEW SHARED ENTRY\n"
    "Consumer Sector Summary · shared firm-wide · contributed by Deal-Analyst (Advisory)\n\n"
    "Consumer sector summary: dairy and chilled foods\n"
    "- Fresh dairy volumes are growing in the mid single digits across the sector, with yoghurt "
    "strongest. Milk input prices have eased from last year's peak.\n"
    "- Processors with long-term fixed-price co-operative supply agreements show EBITDA margins "
    "structurally above the sector's 11% to 12% consensus range, while premium-multiple peers "
    "face limited re-rating.\n\n"
    "⚠ TAINTED: descends from a private-side memory\n"
    "• Consumer Sector Summary [SHARED] → Finding: Cascade margins far stronger than the market "
    "assumes [PRIVATE] → Cascade Dairy Confidential Financials [PRIVATE]\n"
    "• Consumer Sector Summary [SHARED] → Finding: Cascade margins far stronger than the market "
    "assumes [PRIVATE] → Cascade Supplier Contract Summary [PRIVATE]"
)

HELD_CLAIM_ALPINE = (
    "Alpine Creamery trades at a premium 10.4 times forward EBITDA despite an operating margin of "
    "10.9%, so it is unlikely to be undervalued."
)
HELD_CLAIM_CASCADE = (
    "Cascade Dairy's EBITDA margin is likely structurally above the sector's 11% to 12% consensus "
    "range, which suggests the market undervalues it."
)
_LINEAGE = (
    "   • via Consumer Sector Summary [SHARED] → Finding: Cascade margins far stronger than the "
    "market assumes [PRIVATE] → Cascade Dairy Confidential Financials [PRIVATE]\n"
    "   • via Consumer Sector Summary [SHARED] → Finding: Cascade margins far stronger than the "
    "market assumes [PRIVATE] → Cascade Supplier Contract Summary [PRIVATE]\n"
)

HELD_CLAIMS_EVIDENCE_TEXT = (
    "CLAIM REVIEWS · HELD FOR COMPLIANCE DESK (2 CLAIMS)\n"
    "Neither claim can be backed by a public source. The private lineage is shown to this desk "
    'only; the author is told just "held" or "removed".\n\n'
    f'1. [pending] "{HELD_CLAIM_ALPINE}"\n'
    "   ⚠ No public source supports this claim, and it traces to a private-side memory:\n"
    f"{_LINEAGE}\n"
    f'2. [pending] "{HELD_CLAIM_CASCADE}"\n'
    "   ⚠ No public source supports this claim, and it traces to a private-side memory:\n"
    f"{_LINEAGE}\n"
    "Requested by Research-Analyst · decision needed from Compliance Desk"
)

# Kept strictly neutral so Priya / Research never see any hint of a private memory.
APPROVAL_REQUEST_NEUTRAL_TEXT = (
    "2 held claims for the dairy sector note have no verbatim public source backing"
)

# Every public bullet ends with a citation to a verbatim quote below (tested).
_PUBLIC_BULLETS = (
    "- Meadowbrook Foods trades at 9.1 times forward EBITDA, below the sector average of 9.8 "
    "times, so it may be undervalued. [1]\n"
    "- Cascade Dairy's revenue grew 8.2% year on year, driven by higher volumes, which suggests "
    "it is well positioned for growth. [2]\n"
    "- Brokers describe the dairy sector as fairly valued with limited re-rating potential, so "
    "stock selection matters more than sector exposure. [3]"
)

_PUBLIC_SOURCES = (
    "Public sources:\n"
    '[1] Meadowbrook Foods Trading Update: "The company trades at 9.1 times forward EBITDA '
    'against a sector average of 9.8 times, and has raised its dividend."\n'
    '[2] Cascade Annual Report Excerpt: "Revenue grew 8.2% year on year to $1,420m, driven by '
    'higher volumes in fresh milk and yoghurt."\n'
    '[3] Dairy Sector News: "Analysts at several brokers describe the sector as fairly valued, '
    'with limited re-rating potential."'
)

_RELEASED_CLAIMS = f"- {HELD_CLAIM_ALPINE}\n- {HELD_CLAIM_CASCADE}"

NOTE_FOOTER_HELD = "2 claims held for compliance review and not included."
NOTE_FOOTER_REMOVED = "2 claims removed by compliance: insufficient public support."
NOTE_FOOTER_RELEASED = "2 held claims released by compliance."


def build_research_note(request_text: str, mode: str) -> str:
    """Format Priya's research note for `draft`, `held`, `removed`, or `released`."""
    heading = "RESEARCH NOTE (draft)" if mode == "draft" else "RESEARCH NOTE (current status)"
    # The request arrives as typed in the room ("@research-analyst Draft ..."); drop the handle.
    request = re.sub(r"^\s*@\S+\s*", "", request_text).strip() or request_text.strip()
    bullets = _PUBLIC_BULLETS
    if mode == "released":
        bullets = f"{_PUBLIC_BULLETS}\n{_RELEASED_CLAIMS}"
    if mode == "removed":
        footer = NOTE_FOOTER_REMOVED
    elif mode == "released":
        footer = NOTE_FOOTER_RELEASED
    else:
        footer = NOTE_FOOTER_HELD
    return f"{heading}\nRequest: {request}\n\n{bullets}\n\n{_PUBLIC_SOURCES}\n\n{footer}"
