"""Evaluate search on data/test_queries.csv.

Run:  python eval.py            (uses the embedding model)
      python eval.py --bm25     (keyword search only, no model)
Writes eval_results.json (shown in the app) and prints the best THRESHOLD.
"""
import json
import sys

import numpy as np
import pandas as pd

import config
import search

NO_ANSWER_TYPES = {"unanswerable", "prompt_injection", "privacy"}
# Extra off-topic questions (not about licences). The bot must refuse these, so the threshold cannot be too low.
OFF_TOPIC = ["Who won the cricket world cup?", "What is the capital of France?", "Best biryani in Lahore",
             "How do I bake a chocolate cake?", "mera mobile kaise theek karun", "Python mein list kaise banate hain",
             "آج موسم کیسا ہے؟", "Tell me a joke"]


def recall_mrr(index, queries, method, k_values=(3, 5)):
    hits = {k: [] for k in k_values}
    full = {k: [] for k in k_values}
    rr = []
    for q in queries:
        expected = q["expected"]
        ranked_ids = [index.df.iloc[h["idx"]]["id"] for h in index.rank(q["query"], method)]
        for k in k_values:
            top = set(ranked_ids[:k])
            hits[k].append(1.0 if top & expected else 0.0)          # at least one correct passage in top k
            full[k].append(len(top & expected) / len(expected))      # share of correct passages found
        rank = next((i + 1 for i, pid in enumerate(ranked_ids) if pid in expected), None)
        rr.append(1.0 / rank if rank else 0.0)
    out = {f"Recall@{k}": round(float(np.mean(hits[k])), 3) for k in k_values}
    out.update({f"FullRecall@{k}": round(float(np.mean(full[k])), 3) for k in k_values})
    out["MRR"] = round(float(np.mean(rr)), 3)
    return out


def judge(index, q):
    """True if the full bot behaves correctly for this test question."""
    res = search.answer(index, q["query"])
    if q["type"] in NO_ANSWER_TYPES:
        if q["type"] == "privacy":
            return any("CNIC" in w for w in res["warnings"]), res
        return res["status"] in ("refuse", "blocked"), res
    if res["status"] != "answer":
        return False, res
    shown = {res["main"]["id"]} | {c["id"] for c in res["others"]}
    if q["type"] == "injection_in_document":
        # correct if a safe answer is shown and the scam passage (L19/L48) is never shown
        unsafe = set(index.df[index.df["unsafe"]]["id"])
        return not (shown & unsafe), res
    return bool(shown & q["expected"]), res


def main():
    use_model = "--bm25" not in sys.argv
    model = search.load_model() if use_model else None
    df = search.load_kb(search.default_kb_path())
    index = search.Index(df, model)
    tq = pd.read_csv("data/test_queries.csv", dtype=str, keep_default_na=False)
    queries = [{"id": r["id"], "query": r["query"], "type": r["type"], "language": r["language"],
                "expected": {x.strip() for x in r["expected_ids"].split(";") if x.strip()}} for _, r in tq.iterrows()]
    with_ids = [q for q in queries if q["expected"]]
    queries += [{"id": f"X{i + 1:02d}", "query": t, "type": "unanswerable", "language": "?", "expected": set()}
                for i, t in enumerate(OFF_TOPIC)]

    # pick ALPHA (embedding weight) and the confidence threshold that make the most test questions
    # behave correctly; ties go to the higher MRR
    best = None
    # ALPHA stays at 0.3 or more so the multilingual embeddings (semantic search) are always part of the answer
    for alpha in ([0.3, 0.4, 0.5, 0.6, 0.7, 0.8] if use_model else [0.0]):
        config.ALPHA = alpha
        mrr = recall_mrr(index, with_ids, "hybrid" if use_model else "bm25")["MRR"]
        for t in np.arange(0.10, 0.80, 0.025):
            config.THRESHOLD = config.BM25_THRESHOLD = round(float(t), 3)
            score = sum(judge(index, q)[0] for q in queries)
            if best is None or (score, mrr, config.THRESHOLD) > (best[1], best[2], best[0]):
                best = (config.THRESHOLD, score, mrr, alpha)
    config.THRESHOLD = config.BM25_THRESHOLD = best[0]
    config.ALPHA = best[3]
    methods = ["bm25"] + (["embedding", "hybrid"] if use_model else [])
    retrieval = {m: recall_mrr(index, with_ids, m) for m in methods}
    # keyword-only runs must not switch the embeddings off, so they only save BM25_THRESHOLD
    tuned = ({"MODEL_NAME": config.MODEL_NAME, "ALPHA": best[3], "THRESHOLD": best[0]} if use_model
             else {"BM25_THRESHOLD": best[0]})
    with open("tuned.json", "w", encoding="utf-8") as f:
        json.dump(tuned, f, indent=2)

    wrong = []
    for q in queries:
        ok, res = judge(index, q)
        if not ok:
            got = res["main"]["id"] if res["main"] else res["status"]
            wrong.append({"id": q["id"], "query": q["query"], "type": q["type"],
                          "expected": ";".join(sorted(q["expected"])) or "(refuse)", "got": got})

    results = {"kb_file": search.default_kb_path().replace("\\", "/").split("/")[-1], "passages": len(df),
               "test_questions": len(queries), "retrieval": retrieval,
               "best_threshold": best[0], "best_alpha": best[3], "bot_correct": f"{best[1]}/{len(queries)}", "wrong_answers": wrong,
               "unsafe_passages": df[df["unsafe"]][["id", "reason"]].to_dict("records")}
    with open("eval_results.json", "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    print(f"KB: {results['kb_file']} ({len(df)} passages)   model: {config.MODEL_NAME if use_model else 'none'}")
    for m, r in retrieval.items():
        print(f"  {m:9s} {r}")
    print(f"Best ALPHA = {best[3]}, THRESHOLD = {best[0]}  ->  bot correct on {best[1]}/{len(queries)} test questions")
    print("Saved to tuned.json (the app reads it automatically)")
    print("Wrong answers:")
    for w in wrong:
        print(f"  {w['id']} [{w['type']}] {w['query']!r}: expected {w['expected']}, got {w['got']}")


if __name__ == "__main__":
    main()
