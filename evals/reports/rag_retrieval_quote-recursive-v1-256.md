# RAG retrieval eval — `quote-recursive-v1-256`

golden set `8d2d81fb78eb` · labels=**quote** · 54 queries (43 answerable) · fetch_k=30 · unlocated rerank slots=0
gold quotes no chunk contains (unreachable): none

## Aggregate (answerable queries only)

| metric | vector | bm25 | hybrid | rerank | bm25_rerank | hybrid_rerank |
|---|---|---|---|---|---|---|
| mrr | 0.563 | 0.374 | 0.576 | 0.595 | 0.567 | 0.593 |
| recall_at_1 | 0.337 | 0.221 | 0.337 | 0.372 | 0.360 | 0.395 |
| hit_at_1 | 0.465 | 0.279 | 0.465 | 0.465 | 0.442 | 0.488 |
| ndcg_at_1 | 0.465 | 0.279 | 0.450 | 0.465 | 0.442 | 0.488 |
| precision_at_1 | 0.465 | 0.279 | 0.465 | 0.465 | 0.442 | 0.488 |
| recall_at_3 | 0.442 | 0.310 | 0.516 | 0.543 | 0.496 | 0.519 |
| hit_at_3 | 0.558 | 0.395 | 0.651 | 0.698 | 0.651 | 0.674 |
| ndcg_at_3 | 0.440 | 0.303 | 0.483 | 0.527 | 0.489 | 0.524 |
| precision_at_3 | 0.202 | 0.140 | 0.240 | 0.256 | 0.233 | 0.240 |
| recall_at_5 | 0.531 | 0.388 | 0.581 | 0.605 | 0.558 | 0.597 |
| hit_at_5 | 0.698 | 0.512 | 0.721 | 0.744 | 0.721 | 0.721 |
| ndcg_at_5 | 0.481 | 0.340 | 0.513 | 0.552 | 0.517 | 0.553 |
| precision_at_5 | 0.153 | 0.107 | 0.167 | 0.177 | 0.163 | 0.172 |
| recall_at_10 | 0.682 | 0.496 | 0.651 | 0.671 | 0.620 | 0.640 |
| hit_at_10 | 0.860 | 0.651 | 0.791 | 0.814 | 0.767 | 0.791 |
| ndcg_at_10 | 0.541 | 0.380 | 0.542 | 0.580 | 0.543 | 0.573 |
| precision_at_10 | 0.107 | 0.074 | 0.102 | 0.105 | 0.098 | 0.098 |

## recall_at_5 by query type

| type | n | vector | bm25 | hybrid | rerank | bm25_rerank | hybrid_rerank |
|---|---|---|---|---|---|---|---|
| acronym | 8 | 0.94 | 0.69 | 1.00 | 1.00 | 1.00 | 1.00 |
| factoid | 6 | 0.50 | 0.33 | 0.58 | 0.67 | 0.42 | 0.75 |
| multihop | 15 | 0.32 | 0.14 | 0.30 | 0.33 | 0.30 | 0.28 |
| paraphrase | 14 | 0.54 | 0.50 | 0.64 | 0.64 | 0.64 | 0.64 |

## hit_at_5 by query type

| type | n | vector | bm25 | hybrid | rerank | bm25_rerank | hybrid_rerank |
|---|---|---|---|---|---|---|---|
| acronym | 8 | 1.00 | 0.75 | 1.00 | 1.00 | 1.00 | 1.00 |
| factoid | 6 | 0.67 | 0.50 | 0.83 | 0.83 | 0.67 | 0.83 |
| multihop | 15 | 0.67 | 0.33 | 0.53 | 0.60 | 0.60 | 0.53 |
| paraphrase | 14 | 0.57 | 0.57 | 0.71 | 0.71 | 0.71 | 0.71 |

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

## Misses (rerank, answerable, no gold quote match in top 5)

- `x-01` (multihop) top1=M300_RTK_User_Manual_EN_v4.0.pdf:26-26 — A Matrice 300 RTK is hovering outside our fence. Could a handheld jammer reach it, and how far can the aircraft stay linked to its operator?
- `x-04` (multihop) top1=M300_RTK_User_Manual_EN_v4.0.pdf:78-78 — What jamming or GPS interference methods exist against a drone like the Matrice 300 RTK, and how does that aircraft react if its control link is lost?
- `ac-06` (paraphrase) top1=AC_107-2A.pdf:26-26 — Can a coworker who isn't certified fly my drone while I stand next to them?
- `ac-11` (multihop) top1=AC_107-2A.pdf:80-80 — I built my own drone from parts and want to fly it at night over a crowded stadium event. What stands in my way?
- `ac-14` (multihop) top1=AC_107-2A.pdf:80-80 — Can a Category 2 drone be flown over people after dark, and what do I need to do about lighting?
- `atp-05` (paraphrase) top1=atp3-01-81.pdf:35-35 — We found a crashed enemy quadcopter; what do we do before touching it?
- `atp-06` (paraphrase) top1=M300_RTK_User_Manual_EN_v4.0.pdf:93-93 — What are the fire-permission levels for engaging unknown drones, and which one is the most restrictive?
- `atp-11` (multihop) top1=AC_107-2A.pdf:46-46 — What can a defender exploit to figure out where the person flying a drone is standing?
- `m300-02` (factoid) top1=M300_RTK_User_Manual_EN_v4.0.pdf:22-22 — What wind speed is too strong to fly the Matrice 300 RTK safely?
- `m300-06` (paraphrase) top1=M300_RTK_User_Manual_EN_v4.0.pdf:105-105 — How heavy a load can the Matrice 300 RTK carry, and what is the heaviest it can be at liftoff?
- `m300-10` (multihop) top1=M300_RTK_User_Manual_EN_v4.0.pdf:31-31 — We are running Matrice 300 RTK missions at a site that drops to minus 15 C at night. What should we do about the batteries, and is that temperature even within what the aircraft is rated for?
