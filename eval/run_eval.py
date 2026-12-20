"""Score retrieval with and without re-ranking. Usage: run_eval.py [--answers]

--answers also asks Claude every question (costs roughly $0.50-1.00) and checks
number answers and "couldn't find" replies automatically.
"""

import json
import sys
from pathlib import Path

from ask10k.answer import NOT_FOUND, answer
from ask10k.embed import embed_query
from ask10k.metrics import is_hit, recall_at_k, reciprocal_rank
from ask10k.pipeline import _index, retrieve
from ask10k.rerank import rerank
from ask10k.search import search

HERE = Path(__file__).parent
CANDIDATES = 20


def load_questions():
    with (HERE / "questions.jsonl").open() as f:
        return [json.loads(line) for line in f]


def first_hit(results, q):
    for position, chunk in enumerate(results, 1):
        if is_hit(chunk, q):
            return position
    return None


def score_retrieval(questions):
    chunks, matrix = _index()
    rows = []
    for q in questions:
        hits = search(embed_query(q["question"]), matrix, CANDIDATES)
        searched = [chunks[i] for i, _ in hits]
        reranked = rerank(q["question"], searched, top_n=CANDIDATES)
        rows.append((q, searched, reranked))
    return rows


def summary_table(rows):
    lines = [
        "| Method | Hit@1 | Hit@5 | MRR |",
        "| --- | --- | --- | --- |",
    ]
    for name, idx in (("Embedding search only", 1), ("Search + re-ranking", 2)):
        n = len(rows)
        at1 = sum(recall_at_k(r[idx], r[0], 1) for r in rows) / n
        at5 = sum(recall_at_k(r[idx], r[0], 5) for r in rows) / n
        mrr = sum(reciprocal_rank(r[idx], r[0]) for r in rows) / n
        lines.append(f"| {name} | {at1:.0%} | {at5:.0%} | {mrr:.2f} |")
    ceiling = sum(recall_at_k(r[1], r[0], CANDIDATES) for r in rows) / len(rows)
    lines.append("")
    lines.append(
        f"{len(rows)} answerable questions. The right chunk was somewhere in the "
        f"top {CANDIDATES} search results for {ceiling:.0%} of them (the most re-ranking can reach)."
    )
    return lines


def changes(rows):
    lines = ["| Question | Search rank | Re-ranked rank |", "| --- | --- | --- |"]
    for q, searched, reranked in rows:
        before, after = first_hit(searched, q), first_hit(reranked, q)
        in5_before = before is not None and before <= 5
        in5_after = after is not None and after <= 5
        if in5_before != in5_after:
            mark = "fixed" if in5_after else "broke"
            lines.append(f"| {q['question']} ({mark}) | {before or '-'} | {after or '-'} |")
    return lines


def check_answers(questions):
    lines = ["| Question | Check | Result |", "| --- | --- | --- |"]
    passed = checked = 0
    details = []
    for q in questions:
        result = answer(q["question"], retrieve(q["question"]))
        if not q["answerable"]:
            ok, check = NOT_FOUND in result.text, "says it couldn't find it"
        elif q.get("answer"):
            plain = q["answer"].replace(",", "")
            ok = q["answer"] in result.text or plain in result.text.replace(",", "")
            check = f"contains {q['answer']}"
        else:
            details.append((q, result.text))
            continue
        checked += 1
        passed += ok
        lines.append(f"| {q['question']} | {check} | {'pass' if ok else 'FAIL'} |")
        details.append((q, result.text))
    lines.insert(0, f"Automatically checked: {passed}/{checked} passed.\n")
    return lines, details


def main():
    questions = load_questions()
    answerable = [q for q in questions if q["answerable"]]

    rows = score_retrieval(answerable)
    out = ["# Evaluation results", "", "## Retrieval", ""]
    out += summary_table(rows)
    out += ["", "## Where re-ranking changed the top 5", ""] + changes(rows)

    if "--answers" in sys.argv:
        table, details = check_answers(questions)
        out += ["", "## End-to-end answers", ""] + table
        with (HERE / "answers.md").open("w") as f:
            for q, text in details:
                f.write(f"### {q['question']}\n\n{text}\n\n")

    report = "\n".join(out) + "\n"
    (HERE / "results.md").write_text(report)
    print(report)


if __name__ == "__main__":
    main()
