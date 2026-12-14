"""Capture real screenshots of the Project Lighthouse demo, all 8 scenes, from the live web app.

    server/.venv/Scripts/python.exe video/lighthouse/capture_screenshots.py

Expects the demo stack to be running (scripts/lighthouse-demo.ps1): Setu API on :8000, the web
app on :5173 and the three Lighthouse agents on :9401-9403. Reseeds Project Lighthouse first
(fresh rooms, cleared approvals) so the story starts clean, then plays it in four isolated
browser sessions (1440x900 @ 2x) and writes PNGs to video/lighthouse/assets/screenshots/.

Nothing from .env is printed: it is read into the seeder's environment only, and the seeder's
output is discarded. Trace ids and counts the video needs go to assets/capture-facts.json.
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

from playwright.async_api import BrowserContext, Page, async_playwright, expect

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SERVER = ROOT / "server"
SHOTS = HERE / "assets" / "screenshots"
CACHE = HERE / ".cache"
WEB = os.environ.get("LIGHTHOUSE_WEB", "http://localhost:5173")
API = os.environ.get("LIGHTHOUSE_API", "http://127.0.0.1:8000")
T = 60_000

sys.path.insert(0, str(ROOT / "examples"))
from lighthouse.lighthouse_data import (  # noqa: E402
    COMPLIANCE_REMOVAL_REASON,
    DEAL_QUESTION,
    PASSWORD,
    RESEARCH_QUESTION,
    RESEARCH_STATUS_QUESTION,
)


def check_stack() -> None:
    urls = [f"{API}/healthz", WEB] + [
        f"http://127.0.0.1:{p}/.well-known/agent-card.json" for p in (9401, 9402, 9403)
    ]
    down = []
    for u in urls:
        try:
            with urllib.request.urlopen(u, timeout=5) as r:
                if r.status >= 500:
                    down.append(u)
        except Exception:
            down.append(u)
    if down:
        sys.exit(
            "Demo stack is not running; start it with scripts/lighthouse-demo.ps1. Down: "
            + ", ".join(down)
        )


def dotenv() -> dict[str, str]:
    env: dict[str, str] = {}
    f = ROOT / ".env"
    if f.exists():
        for line in f.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            v = v.strip()
            if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
                v = v[1:-1]
            env[k.strip()] = v
    return env


def reseed() -> dict:
    CACHE.mkdir(parents=True, exist_ok=True)
    cast_file = CACHE / "cast.json"
    cast_file.unlink(missing_ok=True)
    env = {**os.environ, **dotenv(), "PYTHONPATH": str(ROOT / "examples")}
    r = subprocess.run(
        [sys.executable, "-m", "lighthouse.lighthouse_seed", "--web-url", WEB, "--cast-file", str(cast_file)],
        cwd=SERVER,
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
    )
    if r.returncode != 0:
        # Only the exception line: never echo environment values.
        last = (r.stderr.strip().splitlines() or ["(no output)"])[-1]
        sys.exit(f"lighthouse_seed failed: {last}")
    return json.loads(cast_file.read_text(encoding="utf-8"))


class Person:
    def __init__(self, key: str, ctx: BrowserContext, page: Page) -> None:
        self.key, self.ctx, self.page = key, ctx, page

    async def login(self, email: str) -> None:
        p = self.page
        await p.goto(WEB)
        await p.get_by_label("Email").fill(email)
        await p.get_by_label("Password").fill(PASSWORD)
        await p.get_by_role("button", name="Sign in").click()
        await expect(p.get_by_test_id("whoami")).to_be_visible(timeout=T)

    async def go(self, url: str) -> None:
        await self.page.goto(url)

    async def shot(self, name: str) -> None:
        await self.page.wait_for_timeout(600)  # let toasts/animations settle
        path = SHOTS / f"{name}.png"
        await self.page.screenshot(path=str(path))
        print(f"  saved {path.relative_to(ROOT)}")

    async def ask(self, prefix: str, text: str, skill: str | None = None) -> None:
        p = self.page
        box = p.get_by_label("Message")
        await box.click()
        await box.press_sequentially(prefix)
        await expect(p.get_by_role("listbox", name="Mention suggestions")).to_be_visible(timeout=T)
        await box.press("Enter")
        if skill:
            sk = p.get_by_label("Skill")
            await expect(sk).to_be_visible(timeout=T)
            await sk.fill(skill)
            await box.click()
        await box.press_sequentially(text, delay=5)
        await p.get_by_role("button", name="Send").click()


async def main() -> None:
    check_stack()
    print("Reseeding Project Lighthouse...")
    cast = reseed()
    start = {c["key"]: c["start"] for c in cast["cast"]}
    email = {c["key"]: c["email"] for c in cast["cast"]}
    SHOTS.mkdir(parents=True, exist_ok=True)
    facts: dict[str, object] = {}

    async with async_playwright() as pw:
        # Prefer Playwright's Chromium; fall back to the installed Edge or Chrome.
        browser = None
        for channel in (None, "msedge", "chrome"):
            try:
                browser = await pw.chromium.launch(channel=channel) if channel else await pw.chromium.launch()
                break
            except Exception:
                continue
        if browser is None:
            sys.exit("No Chromium-family browser found (run `playwright install chromium`).")
        people: dict[str, Person] = {}
        for key in ("dan", "priya", "carla", "admin"):
            ctx = await browser.new_context(
                viewport={"width": 1440, "height": 900}, device_scale_factor=2
            )
            people[key] = Person(key, ctx, await ctx.new_page())
            await people[key].login(email[key])
        dan, priya, carla, admin = (people[k] for k in ("dan", "priya", "carla", "admin"))

        # ---- Scene 1: Dan asks the deal agent; a signed, confidential finding comes back.
        print("Scene 1")
        await dan.go(start["dan"])
        await expect(dan.page.get_by_test_id("live")).to_contain_text("live", timeout=T)
        await dan.ask("@deal", DEAL_QUESTION)
        msgs = dan.page.get_by_test_id("messages")
        result = msgs.locator('article[data-kind="result"]').last
        await expect(result).to_contain_text("19.4%", timeout=T)
        await expect(result).to_contain_text("Northfield Co-operative")
        await expect(result).to_contain_text("signed by Setu", timeout=T)
        await result.scroll_into_view_if_needed()
        await dan.shot("01-dan-deal-room")

        # ---- Scene 2: the tainted shared summary, seen from Compliance.
        print("Scene 2")
        await carla.go(start["carla"])
        await expect(carla.page.get_by_test_id("live")).to_contain_text("live", timeout=T)
        cmsgs = carla.page.get_by_test_id("messages")
        tainted = cmsgs.locator("article", has_text="TAINTED").last
        await expect(tainted).to_contain_text("Consumer Sector Summary", timeout=T)
        await tainted.scroll_into_view_if_needed()
        await tainted.evaluate("e => e.scrollIntoView({block: 'center'})")
        await carla.shot("02-tainted-summary")

        # ---- Scene 3: Priya's draft note: public receipts only, 2 claims held.
        print("Scene 3")
        await priya.go(start["priya"])
        await expect(priya.page.get_by_test_id("live")).to_contain_text("live", timeout=T)
        await priya.ask("@research", RESEARCH_QUESTION)
        pmsgs = priya.page.get_by_test_id("messages")
        draft = pmsgs.locator('article[data-kind="result"]', has_text="RESEARCH NOTE (draft)").last
        await expect(draft).to_contain_text(
            "2 claims held for compliance review and not included.", timeout=T
        )
        await expect(draft).to_contain_text("signed by Setu", timeout=T)
        await draft.evaluate("e => e.scrollIntoView({block: 'end'})")
        await priya.shot("03-priya-draft-note")

        # ---- Scene 4: the barrier holds both ways: hidden spans, and only her own room.
        print("Scene 4")
        await priya.page.get_by_role("tab", name="Work").click()
        card = priya.page.locator('[data-testid="task-card"][data-state="completed"]').first
        await expect(card).to_be_visible(timeout=T)
        await card.get_by_role("link", name="View trace").click()
        summary = priya.page.get_by_test_id("trace-summary")
        await expect(summary).to_contain_text("rooms your department cannot see", timeout=T)
        m = re.search(r"#/traces/([^/?#]+)", priya.page.url)
        trace_id = m.group(1) if m else ""
        facts["trace_id"] = trace_id
        hidden = re.search(r"(\d+) more are in rooms", await summary.inner_text())
        facts["priya_hidden_spans"] = int(hidden.group(1)) if hidden else None
        await priya.shot("04-priya-hidden-trace")
        await priya.go(f"{WEB}/#/rooms")
        await expect(priya.page.get_by_role("link", name=re.compile("Consumer research desk")).first).to_be_visible(timeout=T)
        await priya.shot("04b-priya-rooms-isolated")

        # ---- Scene 5: Carla sees only the held claims with lineage, and the approval gate.
        print("Scene 5")
        held = cmsgs.locator("article", has_text="HELD FOR COMPLIANCE DESK").last
        await expect(held).to_contain_text("Cascade Dairy Confidential Financials", timeout=T)
        await held.evaluate("e => e.scrollIntoView({block: 'center'})")
        await carla.shot("05-carla-held-claims-and-inbox")
        await carla.go(f"{WEB}/#/inbox")
        asked = carla.page.locator('[data-testid="notification"][data-event="approval.requested"]').filter(
            has_text="Your decision is needed"
        )
        await expect(asked.first).to_contain_text("Approval needed from Compliance Desk", timeout=T)
        await carla.shot("05b-carla-inbox-approval")

        # ---- Scene 6: Carla denies release with a written reason.
        print("Scene 6")
        target = asked.first
        await target.get_by_label("Note (optional)").fill(COMPLIANCE_REMOVAL_REASON)
        await target.get_by_role("button", name="Deny").hover()
        await carla.shot("06-carla-denied-reason")
        await target.get_by_role("button", name="Deny").click()
        await expect(carla.page.get_by_role("status").filter(has_text="Denied")).to_be_visible(timeout=T)
        # The decision is recorded: the claim.review task is rejected in Compliance's room.
        await carla.go(start["carla"])
        await carla.page.get_by_role("tab", name="Work").click()
        rejected = carla.page.locator('[data-testid="task-card"][data-state="rejected"]').first
        await expect(rejected).to_be_visible(timeout=T)
        await rejected.evaluate("e => e.scrollIntoView({block: 'center'})")
        await carla.shot("06b-carla-decision-recorded")

        # ---- Scene 7: Priya's final note, neutral line, no hint of why.
        print("Scene 7")
        await priya.go(start["priya"])
        await expect(priya.page.get_by_test_id("live")).to_contain_text("live", timeout=T)
        await priya.ask("@research", RESEARCH_STATUS_QUESTION, skill="note.status")
        pmsgs = priya.page.get_by_test_id("messages")
        final = pmsgs.locator('article[data-kind="result"]', has_text="RESEARCH NOTE (current status)").last
        await expect(final).to_contain_text(
            "2 claims removed by compliance: insufficient public support.", timeout=T
        )
        await expect(final).to_contain_text("signed by Setu", timeout=T)
        await final.evaluate("e => e.scrollIntoView({block: 'end'})")
        await priya.shot("07-priya-final-note")

        # ---- Scene 8: the auditor verifies the chain and sees the whole trace.
        print("Scene 8")
        await admin.go(f"{WEB}/#/audit")
        await expect(admin.page.get_by_test_id("audit-row").first).to_be_visible(timeout=T)
        more = admin.page.get_by_role("button", name="Load more")
        while await more.count():
            await more.click()
            await admin.page.wait_for_timeout(400)
        await admin.page.get_by_role("button", name="Verify chain").click()
        verdict = admin.page.get_by_test_id("verify-result")
        await expect(verdict).to_contain_text("Intact", timeout=T)
        facts["audit_verify"] = await verdict.inner_text()
        await admin.page.get_by_label("Filter events").fill("approval.denied")
        rows = admin.page.get_by_test_id("audit-row")
        await expect(rows.first).to_be_visible(timeout=T)
        n = await rows.count()
        for i in range(n - 1, -1, -1):  # newest last: open denials from the end until Carla's
            await rows.nth(i).click()
            if await admin.page.locator("pre", has_text=COMPLIANCE_REMOVAL_REASON).count():
                break
            await rows.nth(i).click()
        pre = admin.page.locator("pre", has_text=COMPLIANCE_REMOVAL_REASON)
        await expect(pre).to_be_visible(timeout=T)
        await admin.page.evaluate("window.scrollTo(0, 0)")
        await admin.page.locator("main, body").first.evaluate("e => e.scrollTop = 0")
        await admin.shot("08-auditor-verify-chain")

        await admin.go(f"{WEB}/#/traces/{trace_id}")
        asum = admin.page.get_by_test_id("trace-summary")
        await expect(asum).to_contain_text("step", timeout=T)
        await expect(asum).not_to_contain_text("cannot see")
        facts["auditor_hidden_spans"] = 0
        facts["auditor_trace_summary"] = await asum.inner_text()
        facts["priya_trace_summary"] = None
        await admin.shot("08b-auditor-full-trace")

        for p in people.values():
            await p.ctx.close()
        await browser.close()

    (HERE / "assets" / "capture-facts.json").write_text(json.dumps(facts, indent=2), encoding="utf-8")
    print("Done.")


if __name__ == "__main__":
    asyncio.run(main())
