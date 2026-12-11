# Error analysis

Results on `test_queries.csv` with `license_kb_v2.csv` (hybrid search, ALPHA 0.5, threshold 0.325):

| Method | Recall@3 | Recall@5 | MRR |
|---|---|---|---|
| BM25 (keywords) | 0.852 | 0.926 | 0.790 |
| Embeddings only | 0.704 | 0.704 | 0.633 |
| **Hybrid (used)** | **0.889** | **0.926** | 0.712 |

Hybrid finds the right passage in the top 3 most often, so we use it. Bot correct on 32 of 38 test questions
(30 from test_queries.csv plus 8 off-topic questions that must be refused).

## Three wrong answers and why

**1. Q01 "How do I get a driving licence in Punjab?": expected L02, got L101.**
L101 ("you must pass both the e-sign test and the road test") shares the words *driving licence* and *Punjab*
and is short, so BM25 scores it higher than the longer step-by-step passage L02. The answer is true but incomplete.
Fix idea: give a small boost to passages that list steps when the question starts with "how do I".

**2. Q10 "How do I renew my licence?": expected L13 (renewal documents), got L71 (renewal without original licence).**
Both passages are about renewal. L71's title contains "renewal" twice and is very short, so it wins on keywords.
The question is vague: it doesn't say whether the user wants documents, fees or steps.
Fix idea: when several passages share the same topic, show the general one (documents) first.

**3. Q25 "bike aur car dono ka licence ek saath banwaun to fee kaun si lagegi": expected L22, got L55.**
L55 is the official DLIMS fee for "Motorcycle + Car/Jeep", which actually answers the question with exact numbers.
L22 states the general rule (the higher category's fee applies). Our answer is correct and arguably more useful,
but it isn't the passage the test expected.

## What we learned
- Short passages with the exact keywords can beat longer, more complete ones (Q01, Q10).
- Some "wrong" answers are correct passages that the test file didn't list (Q25).
- Embeddings alone were weaker on this data than keywords, but combining them improved Recall@3 from 0.852 to 0.889.
