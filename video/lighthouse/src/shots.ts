import type { PersonKey } from "./components";

/**
 * Callout boxes on the real screenshots. Coordinates are measured on the 2880x1800 captures
 * viewed at 2420x1512 (so `r(x1, y1, x2, y2)` takes those pixel values) and stored as fractions.
 */
const BX = 2420;
const BY = 1512;
export type Box = { x: number; y: number; w: number; h: number };
const r = (x1: number, y1: number, x2: number, y2: number): Box => ({
  x: x1 / BX,
  y: y1 / BY,
  w: (x2 - x1) / BX,
  h: (y2 - y1) / BY,
});

export type Callout = { box: Box; label: string; at?: string };
export type Shot = {
  src: string;
  weight: number;
  /** Where the camera drifts to (fractions) and how far it zooms. */
  focus: { x: number; y: number; zoom: number };
  callouts: Callout[];
};
export type ShotSceneDef = {
  id: string;
  number: number;
  title: string;
  who: PersonKey;
  window: string;
  shots: Shot[];
};

const s = (f: string) => `screenshots/${f}`;

export const SHOT_SCENES: ShotSceneDef[] = [
  {
    id: "s1",
    number: 1,
    title: "Monday: the deal agent reads the files",
    who: "dan",
    window: "Project Lighthouse: deal room",
    shots: [
      {
        src: s("01-dan-deal-room.png"),
        weight: 1,
        focus: { x: 0.58, y: 0.42, zoom: 1.32 },
        callouts: [
          { box: r(1122, 18, 1580, 98), label: "Private room · Advisory only", at: "Advisory only" },
          { box: r(1000, 565, 1895, 875), label: "From the confidential files: 19.4%, Northfield Co-operative", at: "19.4%" },
          { box: r(1012, 942, 1196, 982), label: "✓ signed by Setu (Ed25519)", at: "Setu signs" },
        ],
      },
    ],
  },
  {
    id: "s2",
    number: 2,
    title: "The finding spreads into shared memory",
    who: "carla",
    window: "Compliance desk: claim reviews",
    shots: [
      {
        src: s("02-tainted-summary.png"),
        weight: 1,
        focus: { x: 0.59, y: 0.62, zoom: 1.3 },
        callouts: [
          { box: r(988, 610, 1812, 682), label: "Deal-Analyst contributes a shared summary", at: "contributes" },
          { box: r(988, 712, 1885, 1018), label: "No deal, no buyer, no margin figure", at: "names no deal" },
          { box: r(988, 1046, 1890, 1220), label: "⚠ TAINTED: lineage to two PRIVATE files", at: "flagged" },
        ],
      },
    ],
  },
  {
    id: "s3",
    number: 3,
    title: "Wednesday: Priya's agent drafts a note",
    who: "priya",
    window: "Consumer research desk",
    shots: [
      {
        src: s("03-priya-draft-note.png"),
        weight: 1,
        focus: { x: 0.59, y: 0.62, zoom: 1.28 },
        callouts: [
          { box: r(1122, 52, 1565, 98), label: "Public side · Research room", at: "draft a note" },
          { box: r(1008, 878, 1885, 1118), label: "Verbatim public receipts [1]–[3]", at: "verbatim public quote" },
          { box: r(1008, 1143, 1600, 1186), label: "2 claims held: count only, never why", at: "held for compliance" },
          { box: r(1012, 1187, 1196, 1225), label: "✓ signed by Setu", at: "told how many" },
        ],
      },
    ],
  },
  {
    id: "s4",
    number: 4,
    title: "The barrier holds both ways",
    who: "priya",
    window: "Trace · Rooms",
    shots: [
      {
        src: s("04-priya-hidden-trace.png"),
        weight: 1.55,
        focus: { x: 0.56, y: 0.27, zoom: 1.35 },
        callouts: [
          { box: r(1256, 212, 1790, 260), label: "4 more steps in rooms she cannot see", at: "more are in rooms" },
          { box: r(656, 332, 2168, 714), label: "Only her own spans: message, policy, A2A call", at: "own steps" },
        ],
      },
      {
        src: s("04b-priya-rooms-isolated.png"),
        weight: 1,
        focus: { x: 0.3, y: 0.2, zoom: 1.5 },
        callouts: [{ box: r(418, 170, 872, 262), label: "One room: her own desk", at: "room list" }],
      },
    ],
  },
  {
    id: "s5",
    number: 5,
    title: "Compliance gets only the flagged claims",
    who: "carla",
    window: "Compliance desk · Inbox",
    shots: [
      {
        src: s("05-carla-held-claims-and-inbox.png"),
        weight: 1.2,
        focus: { x: 0.59, y: 0.38, zoom: 1.28 },
        callouts: [
          { box: r(988, 192, 1905, 292), label: "Only the 2 held claims reach Compliance", at: "two held claims" },
          { box: r(988, 500, 1900, 702), label: "Exact private lineage paths", at: "lineage path" },
        ],
      },
      {
        src: s("05b-carla-inbox-approval.png"),
        weight: 1,
        focus: { x: 0.59, y: 0.25, zoom: 1.4 },
        callouts: [
          { box: r(864, 200, 1856, 316), label: "Approval needed from Compliance Desk", at: "require-approval" },
          { box: r(868, 334, 2030, 564), label: "Four-eyes gate: Approve / Deny", at: "inbox asks" },
        ],
      },
    ],
  },
  {
    id: "s6",
    number: 6,
    title: "Carla removes them, and says why",
    who: "carla",
    window: "Inbox · Compliance desk",
    shots: [
      {
        src: s("06-carla-denied-reason.png"),
        weight: 1.3,
        focus: { x: 0.59, y: 0.27, zoom: 1.45 },
        callouts: [
          { box: r(888, 402, 2008, 470), label: "Written reason", at: "writes down why" },
          { box: r(1036, 476, 1150, 546), label: "Deny release", at: "denies" },
        ],
      },
      {
        src: s("06b-carla-decision-recorded.png"),
        weight: 1,
        focus: { x: 0.58, y: 0.2, zoom: 1.45 },
        callouts: [{ box: r(920, 162, 1902, 404), label: "claim.review rejected · decision recorded", at: "rejected" }],
      },
    ],
  },
  {
    id: "s7",
    number: 7,
    title: "Back on the public side: the final note",
    who: "priya",
    window: "Consumer research desk",
    shots: [
      {
        src: s("07-priya-final-note.png"),
        weight: 1,
        focus: { x: 0.59, y: 0.62, zoom: 1.28 },
        callouts: [
          { box: r(1008, 438, 1365, 480), label: "RESEARCH NOTE (current status)", at: "status" },
          { box: r(1008, 878, 1885, 1118), label: "Public receipts only", at: "only public receipts" },
          { box: r(1008, 1143, 1668, 1186), label: "Neutral line: no reason, no deal", at: "neutral line" },
          { box: r(1012, 1187, 1196, 1225), label: "✓ signed by Setu", at: "publishes" },
        ],
      },
    ],
  },
  {
    id: "s8",
    number: 8,
    title: "A regulator's view",
    who: "admin",
    window: "Audit log · Trace",
    shots: [
      {
        src: s("08-auditor-verify-chain.png"),
        weight: 1.15,
        focus: { x: 0.58, y: 0.3, zoom: 1.3 },
        callouts: [
          { box: r(656, 192, 2168, 272), label: "Verify chain: Intact, every link matches", at: "intact" },
          { box: r(658, 436, 2166, 492), label: "approval.denied · Carla Mendes", at: "denial" },
          { box: r(698, 578, 1592, 612), label: "Her written reason, on the chain", at: "written reason" },
          { box: r(676, 718, 1360, 782), label: "hash → prev hash", at: "right there" },
        ],
      },
      {
        src: s("08b-auditor-full-trace.png"),
        weight: 1,
        focus: { x: 0.6, y: 0.6, zoom: 1.22 },
        callouts: [
          { box: r(656, 212, 1252, 260), label: "7 steps, 0 hidden", at: "nothing hidden" },
          { box: r(888, 850, 2166, 1008), label: "Delegation rooted in Priya", at: "the delegation" },
          { box: r(888, 1018, 2166, 1142), label: "require_approval policy", at: "required approval" },
          { box: r(888, 1152, 2166, 1270), label: "Denied, with Carla's reason", at: "and the denial" },
        ],
      },
    ],
  },
];
