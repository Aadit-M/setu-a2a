import { Fragment, type ReactNode } from "react";
import { lineKind, markLine, type LineKind, type Tag } from "../lib/richtext";

const TAG_CLASS: Record<Tag, string> = {
  private: "bg-red-100 text-red-800",
  shared: "bg-amber-100 text-amber-800",
  public: "bg-green-100 text-green-800",
  claim: "bg-slate-200 text-slate-700",
  pending: "bg-amber-100 text-amber-800",
  cite: "bg-brand-100 text-brand-800",
};

const LINE_CLASS: Record<LineKind, string> = {
  title: "font-semibold tracking-wide text-slate-900",
  warn: "font-medium text-amber-800",
  verdict: "rounded bg-amber-50 px-1 font-medium text-amber-900",
  label: "font-semibold text-slate-900",
  plain: "",
};

/**
 * Multi-line text with light emphasis (see lib/richtext). The rendered text is the original,
 * newlines included; `plain` renders the unmarked pieces (the room uses it for @mentions).
 */
export function RichText({ text, plain }: { text: string; plain?: (piece: string) => ReactNode }) {
  return (
    <p className="whitespace-pre-wrap break-words">
      {text.split("\n").map((line, i) => {
        const cls = LINE_CLASS[lineKind(line, i === 0)];
        const pieces = markLine(line).map((s, j) =>
          s.tag ? (
            <span key={j} data-tag={s.tag} className={`rounded px-1 text-[0.85em] font-semibold ${TAG_CLASS[s.tag]}`}>
              {s.text}
            </span>
          ) : (
            <Fragment key={j}>{plain ? plain(s.text) : s.text}</Fragment>
          ),
        );
        return (
          <Fragment key={i}>
            {i > 0 && "\n"}
            {cls ? <span className={cls}>{pieces}</span> : pieces}
          </Fragment>
        );
      })}
    </p>
  );
}
