# RAG retrieval eval — `recursive-v1-256`

golden set `70f3987b6d8a` · 54 queries (43 answerable) · fetch_k=30 · unlocated rerank slots=0

## Aggregate (answerable queries only)

| metric | vector | hybrid | rerank | hybrid_rerank |
|---|---|---|---|---|
| mrr | 0.647 | 0.498 | 0.680 | 0.704 |
| recall_at_1 | 0.407 | 0.322 | 0.453 | 0.488 |
| hit_at_1 | 0.535 | 0.395 | 0.581 | 0.628 |
| ndcg_at_1 | 0.535 | 0.395 | 0.581 | 0.628 |
| precision_at_1 | 0.535 | 0.395 | 0.581 | 0.628 |
| recall_at_3 | 0.527 | 0.376 | 0.585 | 0.609 |
| hit_at_3 | 0.698 | 0.465 | 0.744 | 0.767 |
| ndcg_at_3 | 0.532 | 0.386 | 0.595 | 0.623 |
| precision_at_3 | 0.349 | 0.233 | 0.380 | 0.395 |
| recall_at_5 | 0.616 | 0.465 | 0.636 | 0.640 |
| hit_at_5 | 0.814 | 0.628 | 0.791 | 0.791 |
| ndcg_at_5 | 0.573 | 0.430 | 0.615 | 0.633 |
| precision_at_5 | 0.260 | 0.181 | 0.288 | 0.284 |
| recall_at_10 | 0.748 | 0.651 | 0.721 | 0.709 |
| hit_at_10 | 0.907 | 0.814 | 0.884 | 0.860 |
| ndcg_at_10 | 0.622 | 0.503 | 0.651 | 0.665 |
| precision_at_10 | 0.188 | 0.151 | 0.179 | 0.181 |

## recall_at_5 by query type

| type | n | vector | hybrid | rerank | hybrid_rerank |
|---|---|---|---|---|---|
| acronym | 8 | 0.94 | 0.94 | 1.00 | 1.00 |
| factoid | 6 | 0.50 | 0.25 | 0.67 | 0.75 |
| multihop | 15 | 0.47 | 0.30 | 0.42 | 0.40 |
| paraphrase | 14 | 0.64 | 0.46 | 0.64 | 0.64 |

## hit_at_5 by query type

| type | n | vector | hybrid | rerank | hybrid_rerank |
|---|---|---|---|---|---|
| acronym | 8 | 1.00 | 1.00 | 1.00 | 1.00 |
| factoid | 6 | 0.67 | 0.33 | 0.83 | 0.83 |
| multihop | 15 | 0.87 | 0.60 | 0.73 | 0.73 |
| paraphrase | 14 | 0.71 | 0.57 | 0.71 | 0.71 |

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

## Misses (rerank, answerable, no gold page in top 5)

- `x-01` (multihop) top1=M300_RTK_User_Manual_EN_v4.0.pdf:26-26 — A Matrice 300 RTK is hovering outside our fence. Could a handheld jammer reach it, and how far can the aircraft stay linked to its operator?
- `x-04` (multihop) top1=M300_RTK_User_Manual_EN_v4.0.pdf:78-78 — What jamming or GPS interference methods exist against a drone like the Matrice 300 RTK, and how does that aircraft react if its control link is lost?
- `ac-06` (paraphrase) top1=AC_107-2A.pdf:26-26 — Can a coworker who isn't certified fly my drone while I stand next to them?
- `ac-11` (multihop) top1=AC_107-2A.pdf:80-80 — I built my own drone from parts and want to fly it at night over a crowded stadium event. What stands in my way?
- `atp-05` (paraphrase) top1=atp3-01-81.pdf:35-35 — We found a crashed enemy quadcopter; what do we do before touching it?
- `atp-06` (paraphrase) top1=M300_RTK_User_Manual_EN_v4.0.pdf:93-93 — What are the fire-permission levels for engaging unknown drones, and which one is the most restrictive?
- `atp-11` (multihop) top1=AC_107-2A.pdf:46-46 — What can a defender exploit to figure out where the person flying a drone is standing?
- `m300-02` (factoid) top1=M300_RTK_User_Manual_EN_v4.0.pdf:22-22 — What wind speed is too strong to fly the Matrice 300 RTK safely?
- `m300-06` (paraphrase) top1=M300_RTK_User_Manual_EN_v4.0.pdf:105-105 — How heavy a load can the Matrice 300 RTK carry, and what is the heaviest it can be at liftoff?
