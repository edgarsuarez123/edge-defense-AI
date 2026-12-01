# RAG retrieval eval — `page-recursive-v1-256-rerun`

golden set `8d2d81fb78eb` · labels=**page** · 54 queries (43 answerable) · fetch_k=30 · unlocated rerank slots=0
gold quotes no chunk contains (unreachable): none

## Aggregate (answerable queries only)

| metric | vector | bm25 | hybrid | rerank | bm25_rerank | hybrid_rerank |
|---|---|---|---|---|---|---|
| mrr | 0.647 | 0.436 | 0.659 | 0.680 | 0.650 | 0.678 |
| recall_at_1 | 0.407 | 0.252 | 0.391 | 0.453 | 0.442 | 0.477 |
| hit_at_1 | 0.535 | 0.326 | 0.535 | 0.581 | 0.558 | 0.605 |
| ndcg_at_1 | 0.535 | 0.326 | 0.519 | 0.581 | 0.558 | 0.605 |
| precision_at_1 | 0.535 | 0.326 | 0.535 | 0.581 | 0.558 | 0.605 |
| recall_at_3 | 0.527 | 0.353 | 0.589 | 0.585 | 0.574 | 0.597 |
| hit_at_3 | 0.698 | 0.465 | 0.744 | 0.744 | 0.721 | 0.744 |
| ndcg_at_3 | 0.532 | 0.354 | 0.561 | 0.595 | 0.573 | 0.607 |
| precision_at_3 | 0.349 | 0.209 | 0.380 | 0.380 | 0.364 | 0.388 |
| recall_at_5 | 0.616 | 0.442 | 0.678 | 0.636 | 0.589 | 0.628 |
| hit_at_5 | 0.814 | 0.581 | 0.837 | 0.791 | 0.767 | 0.767 |
| ndcg_at_5 | 0.573 | 0.393 | 0.605 | 0.615 | 0.582 | 0.617 |
| precision_at_5 | 0.260 | 0.172 | 0.284 | 0.288 | 0.279 | 0.293 |
| recall_at_10 | 0.748 | 0.581 | 0.709 | 0.721 | 0.659 | 0.690 |
| hit_at_10 | 0.907 | 0.698 | 0.860 | 0.884 | 0.814 | 0.860 |
| ndcg_at_10 | 0.622 | 0.446 | 0.617 | 0.651 | 0.613 | 0.645 |
| precision_at_10 | 0.188 | 0.133 | 0.177 | 0.179 | 0.177 | 0.181 |

## recall_at_5 by query type

| type | n | vector | bm25 | hybrid | rerank | bm25_rerank | hybrid_rerank |
|---|---|---|---|---|---|---|---|
| acronym | 8 | 0.94 | 0.69 | 1.00 | 1.00 | 1.00 | 1.00 |
| factoid | 6 | 0.50 | 0.42 | 0.67 | 0.67 | 0.42 | 0.75 |
| multihop | 15 | 0.47 | 0.23 | 0.48 | 0.42 | 0.39 | 0.37 |
| paraphrase | 14 | 0.64 | 0.54 | 0.71 | 0.64 | 0.64 | 0.64 |

## hit_at_5 by query type

| type | n | vector | bm25 | hybrid | rerank | bm25_rerank | hybrid_rerank |
|---|---|---|---|---|---|---|---|
| acronym | 8 | 1.00 | 0.75 | 1.00 | 1.00 | 1.00 | 1.00 |
| factoid | 6 | 0.67 | 0.67 | 0.83 | 0.83 | 0.67 | 0.83 |
| multihop | 15 | 0.87 | 0.47 | 0.80 | 0.73 | 0.73 | 0.67 |
| paraphrase | 14 | 0.71 | 0.57 | 0.79 | 0.71 | 0.71 | 0.71 |

## Top rerank score: answerable vs unanswerable (for the score cutoff)

| cutoff | answerable kept | unanswerable kept (false answers) |
|---|---|---|
| >= -4 | 33/43 | 8/11 |
| >= -3 | 27/43 | 8/11 |
| >= -2 | 25/43 | 6/11 |
| >= -1 | 23/43 | 5/11 |
| >= 0 | 20/43 | 4/11 |
| >= 1 | 17/43 | 3/11 |
| >= 2 | 10/43 | 3/11 |
| >= 3 | 10/43 | 2/11 |

## Misses (rerank, answerable, no gold page match in top 5)

- `x-01` (multihop) top1=M300_RTK_User_Manual_EN_v4.0.pdf:26-26 — A Matrice 300 RTK is hovering outside our fence. Could a handheld jammer reach it, and how far can the aircraft stay linked to its operator?
- `x-04` (multihop) top1=M300_RTK_User_Manual_EN_v4.0.pdf:78-78 — What jamming or GPS interference methods exist against a drone like the Matrice 300 RTK, and how does that aircraft react if its control link is lost?
- `ac-06` (paraphrase) top1=AC_107-2A.pdf:26-26 — Can a coworker who isn't certified fly my drone while I stand next to them?
- `ac-11` (multihop) top1=AC_107-2A.pdf:80-80 — I built my own drone from parts and want to fly it at night over a crowded stadium event. What stands in my way?
- `atp-05` (paraphrase) top1=atp3-01-81.pdf:35-35 — We found a crashed enemy quadcopter; what do we do before touching it?
- `atp-06` (paraphrase) top1=M300_RTK_User_Manual_EN_v4.0.pdf:93-93 — What are the fire-permission levels for engaging unknown drones, and which one is the most restrictive?
- `atp-11` (multihop) top1=AC_107-2A.pdf:46-46 — What can a defender exploit to figure out where the person flying a drone is standing?
- `m300-02` (factoid) top1=M300_RTK_User_Manual_EN_v4.0.pdf:22-22 — What wind speed is too strong to fly the Matrice 300 RTK safely?
- `m300-06` (paraphrase) top1=M300_RTK_User_Manual_EN_v4.0.pdf:105-105 — How heavy a load can the Matrice 300 RTK carry, and what is the heaviest it can be at liftoff?
