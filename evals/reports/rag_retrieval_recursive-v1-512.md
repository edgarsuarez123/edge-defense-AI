# RAG retrieval eval — `recursive-v1-512`

golden set `70f3987b6d8a` · 54 queries (43 answerable) · fetch_k=30 · unlocated rerank slots=0

## Aggregate (answerable queries only)

| metric | vector | hybrid | rerank | hybrid_rerank |
|---|---|---|---|---|
| mrr | 0.605 | 0.472 | 0.617 | 0.615 |
| recall_at_1 | 0.341 | 0.291 | 0.403 | 0.403 |
| hit_at_1 | 0.465 | 0.372 | 0.512 | 0.512 |
| ndcg_at_1 | 0.450 | 0.357 | 0.496 | 0.496 |
| precision_at_1 | 0.465 | 0.372 | 0.512 | 0.512 |
| recall_at_3 | 0.550 | 0.391 | 0.562 | 0.574 |
| hit_at_3 | 0.744 | 0.488 | 0.674 | 0.674 |
| ndcg_at_3 | 0.517 | 0.375 | 0.549 | 0.553 |
| precision_at_3 | 0.349 | 0.209 | 0.326 | 0.326 |
| recall_at_5 | 0.620 | 0.481 | 0.651 | 0.659 |
| hit_at_5 | 0.814 | 0.605 | 0.767 | 0.767 |
| ndcg_at_5 | 0.547 | 0.421 | 0.593 | 0.597 |
| precision_at_5 | 0.247 | 0.172 | 0.265 | 0.270 |
| recall_at_10 | 0.702 | 0.632 | 0.729 | 0.705 |
| hit_at_10 | 0.814 | 0.791 | 0.837 | 0.814 |
| ndcg_at_10 | 0.580 | 0.472 | 0.619 | 0.616 |
| precision_at_10 | 0.156 | 0.133 | 0.158 | 0.151 |

## recall_at_5 by query type

| type | n | vector | hybrid | rerank | hybrid_rerank |
|---|---|---|---|---|---|
| acronym | 8 | 0.94 | 0.88 | 1.00 | 1.00 |
| factoid | 6 | 0.58 | 0.17 | 0.75 | 0.75 |
| multihop | 15 | 0.44 | 0.31 | 0.43 | 0.46 |
| paraphrase | 14 | 0.64 | 0.57 | 0.64 | 0.64 |

## hit_at_5 by query type

| type | n | vector | hybrid | rerank | hybrid_rerank |
|---|---|---|---|---|---|
| acronym | 8 | 1.00 | 0.88 | 1.00 | 1.00 |
| factoid | 6 | 0.83 | 0.17 | 0.83 | 0.83 |
| multihop | 15 | 0.80 | 0.60 | 0.67 | 0.67 |
| paraphrase | 14 | 0.71 | 0.64 | 0.71 | 0.71 |

## Top rerank score: answerable vs unanswerable (for the score cutoff)

| cutoff | answerable kept | unanswerable kept (false answers) |
|---|---|---|
| >= -4 | 31/43 | 7/11 |
| >= -3 | 28/43 | 7/11 |
| >= -2 | 25/43 | 5/11 |
| >= -1 | 24/43 | 5/11 |
| >= 0 | 19/43 | 5/11 |
| >= 1 | 16/43 | 3/11 |
| >= 2 | 9/43 | 3/11 |
| >= 3 | 8/43 | 2/11 |

## Misses (rerank, answerable, no gold page in top 5)

- `x-01` (multihop) top1=M300_RTK_User_Manual_EN_v4.0.pdf:26-26 — A Matrice 300 RTK is hovering outside our fence. Could a handheld jammer reach it, and how far can the aircraft stay linked to its operator?
- `x-04` (multihop) top1=M300_RTK_User_Manual_EN_v4.0.pdf:37-37 — What jamming or GPS interference methods exist against a drone like the Matrice 300 RTK, and how does that aircraft react if its control link is lost?
- `ac-07` (paraphrase) top1=AC_107-2A.pdf:89-89 — If something goes badly wrong mid-flight, am I allowed to break the flight rules to deal with it, and do I owe the FAA anything afterward?
- `ac-12` (multihop) top1=AC_107-2A.pdf:88-88 — I'm launching right at dusk. What do I need on the aircraft and what do I need on me?
- `ac-14` (multihop) top1=AC_107-2A.pdf:23-23 — Can a Category 2 drone be flown over people after dark, and what do I need to do about lighting?
- `atp-05` (paraphrase) top1=atp3-01-81.pdf:39-39 — We found a crashed enemy quadcopter; what do we do before touching it?
- `atp-06` (paraphrase) top1=atp3-01-81.pdf:48-48 — What are the fire-permission levels for engaging unknown drones, and which one is the most restrictive?
- `atp-11` (multihop) top1=AC_107-2A.pdf:46-46 — What can a defender exploit to figure out where the person flying a drone is standing?
- `m300-02` (factoid) top1=M300_RTK_User_Manual_EN_v4.0.pdf:22-22 — What wind speed is too strong to fly the Matrice 300 RTK safely?
- `m300-06` (paraphrase) top1=M300_RTK_User_Manual_EN_v4.0.pdf:27-27 — How heavy a load can the Matrice 300 RTK carry, and what is the heaviest it can be at liftoff?
