# Chunk-size experiment (vector retrieval only, top-5, 17 labeled questions)

| configuration | chunks | mean tokens | Hit@5 (all) | Hit@5 dev | Hit@5 held-out | Precision@5 | MRR | Recall@5 (capped) |
|---|---|---|---|---|---|---|---|---|
| page-bound 250 | 2618 | 180 | 0.71 | 0.70 | 0.71 | 0.27 | 0.59 | 0.49 |
| page-bound 450 (current) | 1579 | 288 | 0.76 | 0.60 | 1.00 | 0.24 | 0.64 | 0.55 |
| page-bound 800 | 1386 | 320 | 0.71 | 0.60 | 0.86 | 0.21 | 0.58 | 0.53 |
| spanning 450 | 1199 | 423 | 0.71 | 0.60 | 0.86 | 0.33 | 0.63 | 0.56 |
| spanning 800 | 657 | 769 | 0.71 | 0.60 | 0.86 | 0.22 | 0.58 | 0.53 |

Spanning chunks cover several pages, so they have more chances to touch an annotated page; page-bound rows are the like-for-like comparison. Retrieval only: answer quality was not re-measured.
