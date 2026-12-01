# RAG retrieval eval — `recursive-v1-460`

golden set `70f3987b6d8a` · 54 queries (43 answerable) · fetch_k=30 · unlocated rerank slots=0

## Aggregate (answerable queries only)

| metric | vector | hybrid | rerank | hybrid_rerank |
|---|---|---|---|---|
| mrr | 0.639 | 0.517 | 0.635 | 0.637 |
| recall_at_1 | 0.399 | 0.322 | 0.426 | 0.426 |
| hit_at_1 | 0.535 | 0.442 | 0.535 | 0.535 |
| ndcg_at_1 | 0.504 | 0.411 | 0.519 | 0.519 |
| precision_at_1 | 0.535 | 0.442 | 0.535 | 0.535 |
| recall_at_3 | 0.566 | 0.376 | 0.585 | 0.562 |
| hit_at_3 | 0.744 | 0.512 | 0.721 | 0.698 |
| ndcg_at_3 | 0.539 | 0.386 | 0.575 | 0.559 |
| precision_at_3 | 0.357 | 0.209 | 0.364 | 0.349 |
| recall_at_5 | 0.636 | 0.477 | 0.651 | 0.624 |
| hit_at_5 | 0.791 | 0.628 | 0.791 | 0.767 |
| ndcg_at_5 | 0.570 | 0.436 | 0.605 | 0.592 |
| precision_at_5 | 0.251 | 0.181 | 0.274 | 0.265 |
| recall_at_10 | 0.717 | 0.620 | 0.698 | 0.729 |
| hit_at_10 | 0.860 | 0.767 | 0.814 | 0.837 |
| ndcg_at_10 | 0.606 | 0.487 | 0.623 | 0.632 |
| precision_at_10 | 0.158 | 0.128 | 0.165 | 0.170 |

## recall_at_5 by query type

| type | n | vector | hybrid | rerank | hybrid_rerank |
|---|---|---|---|---|---|
| acronym | 8 | 0.94 | 0.81 | 0.94 | 0.94 |
| factoid | 6 | 0.50 | 0.17 | 0.67 | 0.67 |
| multihop | 15 | 0.46 | 0.33 | 0.47 | 0.42 |
| paraphrase | 14 | 0.71 | 0.57 | 0.68 | 0.64 |

## hit_at_5 by query type

| type | n | vector | hybrid | rerank | hybrid_rerank |
|---|---|---|---|---|---|
| acronym | 8 | 1.00 | 0.88 | 1.00 | 1.00 |
| factoid | 6 | 0.67 | 0.17 | 0.83 | 0.83 |
| multihop | 15 | 0.73 | 0.67 | 0.73 | 0.67 |
| paraphrase | 14 | 0.79 | 0.64 | 0.71 | 0.71 |

## Top rerank score: answerable vs unanswerable (for the score cutoff)

| cutoff | answerable kept | unanswerable kept (false answers) |
|---|---|---|
| >= -4 | 30/43 | 7/11 |
| >= -3 | 26/43 | 6/11 |
| >= -2 | 26/43 | 5/11 |
| >= -1 | 25/43 | 5/11 |
| >= 0 | 19/43 | 5/11 |
| >= 1 | 15/43 | 3/11 |
| >= 2 | 11/43 | 3/11 |
| >= 3 | 8/43 | 3/11 |

## Misses (rerank, answerable, no gold page in top 5)

- `x-01` (multihop) top1=M300_RTK_User_Manual_EN_v4.0.pdf:26-26 — A Matrice 300 RTK is hovering outside our fence. Could a handheld jammer reach it, and how far can the aircraft stay linked to its operator?
- `x-04` (multihop) top1=M300_RTK_User_Manual_EN_v4.0.pdf:48-48 — What jamming or GPS interference methods exist against a drone like the Matrice 300 RTK, and how does that aircraft react if its control link is lost?
- `ac-07` (paraphrase) top1=AC_107-2A.pdf:89-89 — If something goes badly wrong mid-flight, am I allowed to break the flight rules to deal with it, and do I owe the FAA anything afterward?
- `ac-12` (multihop) top1=AC_107-2A.pdf:88-88 — I'm launching right at dusk. What do I need on the aircraft and what do I need on me?
- `atp-05` (paraphrase) top1=atp3-01-81.pdf:39-39 — We found a crashed enemy quadcopter; what do we do before touching it?
- `atp-06` (paraphrase) top1=atp3-01-81.pdf:48-48 — What are the fire-permission levels for engaging unknown drones, and which one is the most restrictive?
- `atp-11` (multihop) top1=AC_107-2A.pdf:46-46 — What can a defender exploit to figure out where the person flying a drone is standing?
- `m300-02` (factoid) top1=M300_RTK_User_Manual_EN_v4.0.pdf:22-22 — What wind speed is too strong to fly the Matrice 300 RTK safely?
- `m300-06` (paraphrase) top1=M300_RTK_User_Manual_EN_v4.0.pdf:27-27 — How heavy a load can the Matrice 300 RTK carry, and what is the heaviest it can be at liftoff?
