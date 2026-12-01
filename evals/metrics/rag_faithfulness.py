"""
evals/metrics/rag_faithfulness.py — are the answers supported by the passages they were given?

For every golden query it runs the real retrieval (services.rag.search, top 5), has the local
LLM (Qwen via vLLM) answer from those passages only, splits the answer into factual claims,
and asks the LLM, one claim at a time, whether the passages support the claim.

    faithfulness (per question) = supported claims / all claims in the answer
    reported mean               = mean over answerable questions that produced claims

Honest limits (printed in the report too):
    * The judge is the same 7B model that wrote the answer, so it is lenient. To measure how
      lenient, one claim per question is also judged against passages from a DIFFERENT
      question; the right answer is always "not supported". Its YES rate is the judge's
      false-positive rate. Trust differences between corpora more than the absolute number.
    * This is not the Ragas metric the CI gate names; it is a hand-written equivalent.

Usage (vLLM must be up on :8000; DATABASE_SYNC_URL picks the corpus):
    .venv-training/Scripts/python.exe -m evals.metrics.rag_faithfulness --label recursive-v1-256
"""

import argparse
import csv
import json
import os
import re
import statistics
import sys
from pathlib import Path

import requests
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
load_dotenv(ROOT / ".env")

from services.rag import search  # noqa: E402

VLLM_URL = os.getenv("VLLM_URL", "http://localhost:8000/v1/chat/completions")
MODEL = "Qwen/Qwen2.5-7B-Instruct-AWQ"
TOP_K = 5
ABSTAIN_PHRASE = "not in the provided documents"
GOLDEN = ROOT / "evals" / "golden" / "rag_golden.jsonl"

ANSWER_SYSTEM = (
    "You answer questions about military and drone documents using ONLY the numbered passages "
    "provided. Cite passage numbers like [1]. If the passages do not contain the answer, reply "
    f"exactly: 'Not in the provided documents.' Do not use outside knowledge."
)
CLAIMS_SYSTEM = (
    "Split the answer into its factual claims. Return ONLY a JSON array of short, standalone "
    "sentences (no citations, no pronouns that need the question to be understood). "
    "If the answer contains no factual claim, return []."
)
JUDGE_SYSTEM = (
    "You are a strict fact checker. Reply YES only if the claim is fully supported by the "
    "passages, using nothing outside them. Otherwise reply NO. Reply with one word."
)


# ---------------------------------------------------------------------------
# Pure helpers (unit-tested in test_rag_faithfulness.py)
# ---------------------------------------------------------------------------

def parse_claims(text: str) -> list[str] | None:
    """The first [...] JSON array in the reply, as a list of non-empty strings. None if unusable."""
    start, end = text.find("["), text.rfind("]")
    if start == -1 or end <= start:
        return None
    try:
        items = json.loads(text[start:end + 1])
    except json.JSONDecodeError:
        return None
    if not isinstance(items, list):
        return None
    # The model sometimes nests each claim in its own list: [["claim one"], ["claim two"]].
    flat = [s for item in items for s in (item if isinstance(item, list) else [item])]
    return [s.strip() for s in flat if isinstance(s, str) and s.strip()]


def is_abstention(answer: str) -> bool:
    """
    True only when the answer IS the refusal. An answer that makes claims and then adds
    'Not in the provided documents' for the part it could not answer still has claims to
    check, so it is not an abstention (counting it as one would hide its claims).
    """
    text = re.sub(r"\s+", " ", answer.lower()).strip()
    return ABSTAIN_PHRASE in text and len(text.split()) <= 8


def faithfulness(flags: list[bool]) -> float | None:
    """Share of supported claims; None when there were no claims to check."""
    return sum(flags) / len(flags) if flags else None


def format_passages(passages) -> str:
    return "\n\n".join(
        f"[{i}] ({p.source}, p.{p.page_start}-{p.page_end})\n{p.content}" if p.page_start
        else f"[{i}] ({p.source})\n{p.content}"
        for i, p in enumerate(passages, 1)
    )


# ---------------------------------------------------------------------------
# LLM calls (the `ask` argument lets tests replace the network)
# ---------------------------------------------------------------------------

def chat(system: str, user: str, max_tokens: int = 400) -> str:
    resp = requests.post(
        VLLM_URL,
        json={"model": MODEL, "temperature": 0, "max_tokens": max_tokens,
              "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]},
        timeout=180,
    )
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"]


def is_supported(claim: str, passages_text: str, ask=chat) -> bool:
    reply = ask(JUDGE_SYSTEM, f"Passages:\n{passages_text}\n\nClaim: {claim}\n\nSupported?", 4)
    return reply.strip().upper().startswith("YES")  # anything else, including rambling, is NO


# ---------------------------------------------------------------------------
# The run
# ---------------------------------------------------------------------------

def load_golden() -> list[dict]:
    return [json.loads(line) for line in GOLDEN.read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", required=True)
    ap.add_argument("--limit", type=int, default=0, help="only the first N queries (smoke test)")
    args = ap.parse_args()

    rows = load_golden()[: args.limit or None]
    print(f"corpus db: {os.environ.get('DATABASE_SYNC_URL', '?').rsplit('/', 1)[-1]} | queries: {len(rows)}", flush=True)

    results, texts = [], {}
    for n, row in enumerate(rows, 1):
        passages = search(row["query"], TOP_K, None)
        ptext = format_passages(passages)
        texts[row["id"]] = ptext
        answer = chat(ANSWER_SYSTEM, f"Passages:\n{ptext}\n\nQuestion: {row['query']}", 500)
        claims, flags = None, []
        if row["answerable"] and not is_abstention(answer):
            claims = parse_claims(chat(CLAIMS_SYSTEM, f"Answer:\n{answer}", 500))
            flags = [is_supported(c, ptext) for c in (claims or [])]
        results.append({"id": row["id"], "type": row["type"], "answerable": row["answerable"],
                        "abstained": is_abstention(answer), "answer": answer, "claims": claims,
                        "flags": flags, "faithfulness": faithfulness(flags)})
        print(f"  {n}/{len(rows)} {row['id']}", flush=True)

    # Judge calibration: first claim of each question against passages of the NEXT question.
    with_claims = [r for r in results if r["claims"]]
    ids = [r["id"] for r in results]
    wrong_yes = 0
    for r in with_claims:
        other = ids[(ids.index(r["id"]) + 1) % len(ids)]
        wrong_yes += is_supported(r["claims"][0], texts[other])

    ans = [r for r in results if r["answerable"]]
    scored = [r for r in ans if r["faithfulness"] is not None]
    unans = [r for r in results if not r["answerable"]]
    all_flags = [f for r in scored for f in r["flags"]]
    summary = {
        "label": args.label,
        "answerable": len(ans),
        "scored (had claims)": len(scored),
        "abstained on answerable": sum(r["abstained"] for r in ans),
        "answered but unscorable (parse failed or no claims)": sum(
            1 for r in ans if not r["abstained"] and r["faithfulness"] is None),
        "mean faithfulness (per question)": round(statistics.mean(r["faithfulness"] for r in scored), 3) if scored else None,
        "claim-level supported": f"{sum(all_flags)}/{len(all_flags)}",
        "questions fully faithful (1.0)": sum(r["faithfulness"] == 1.0 for r in scored),
        "judge false-positive rate (mismatched passages)": f"{wrong_yes}/{len(with_claims)}",
        "unanswerable abstained": f"{sum(r['abstained'] for r in unans)}/{len(unans)}",
    }

    out = ROOT / "evals" / "reports"
    with open(out / f"rag_faithfulness_{args.label}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "type", "answerable", "abstained", "n_claims", "n_supported", "faithfulness", "unsupported_claims", "answer"])
        for r in results:
            bad = [c for c, ok in zip(r["claims"] or [], r["flags"]) if not ok]
            w.writerow([r["id"], r["type"], r["answerable"], r["abstained"], len(r["flags"]),
                        sum(r["flags"]), "" if r["faithfulness"] is None else round(r["faithfulness"], 3),
                        json.dumps(bad, ensure_ascii=False), r["answer"].replace("\n", " ")])
    md = "# RAG faithfulness — `" + args.label + "`\n\n" + "\n".join(f"- **{k}**: {v}" for k, v in summary.items() if k != "label") + "\n"
    (out / f"rag_faithfulness_{args.label}.md").write_text(md, encoding="utf-8")
    print("\n" + md)


if __name__ == "__main__":
    main()
