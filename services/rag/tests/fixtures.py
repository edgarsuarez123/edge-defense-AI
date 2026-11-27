"""
services/rag/tests/fixtures.py — the hand-written corpus the retrieval tests run against.

What it is:
    12 short chunks across 3 fake documents, each with a vector we choose by hand.

Why hand-written vectors:
    With a real embedder we cannot know in advance which chunk "should" rank first, so a
    failing test would not tell us whether the code or our expectation was wrong. Here the
    vector space has four named axes, so every expected ranking can be worked out on paper.

The four axes (index in the 768-dim vector):
    0 weather   1 jamming   2 airspace   3 battery
    A chunk's vector is a mix of axes (normalised to length 1), so cosine similarity
    between a query and a chunk is just their dot product.

Deliberate trap (chunk charlie#1, the "keyword-only chunk"):
    Its text contains "Matrice 300 RTK ... limit" but its vector sits on the battery axis,
    far from a weather query. Vector search cannot rank it; keyword search can. It exists
    to prove the hybrid (vector + keyword + RRF) path does something the vector path cannot.
"""

import numpy as np

DIM = 768  # nomic-embed-text-v1.5 output size; the column is VECTOR(768)
AXES = {"weather": 0, "jamming": 1, "airspace": 2, "battery": 3}


def vec(**weights: float) -> np.ndarray:
    """vec(weather=1.0, airspace=0.2) -> unit-length 768-dim vector on those axes."""
    v = np.zeros(DIM, dtype=np.float32)
    for axis, w in weights.items():
        v[AXES[axis]] = w
    return v / np.linalg.norm(v)


# (source_doc, chunk_index, content, vector). Page numbers are derived in conftest.
CHUNKS = [
    # --- alpha: flight rules ------------------------------------------------
    ("alpha_flight_rules.pdf", 0, "Wind above 12 m/s is unsafe for small aircraft. Do not launch in gusts.",
     vec(weather=1.0)),
    ("alpha_flight_rules.pdf", 1, "Light rain reduces visibility; water protection ratings do not cover heavy rain.",
     vec(weather=0.8, airspace=0.2)),
    ("alpha_flight_rules.pdf", 2, "Class B airspace requires ATC authorization before flight.",
     vec(airspace=1.0)),
    ("alpha_flight_rules.pdf", 3, "Night operations require anti-collision lighting visible for three miles.",
     vec(airspace=0.7, weather=0.3)),
    # --- bravo: counter-UAS -------------------------------------------------
    ("bravo_counter_uas.pdf", 0, "Jamming the control link forces most aircraft into return-to-home.",
     vec(jamming=1.0)),
    ("bravo_counter_uas.pdf", 1, "GPS spoofing misleads navigation; detection relies on signal anomalies.",
     vec(jamming=0.9, airspace=0.1)),
    ("bravo_counter_uas.pdf", 2, "Engagement permission levels range from weapons tight to weapons free.",
     vec(jamming=0.3, airspace=0.7)),
    ("bravo_counter_uas.pdf", 3, "Wind affects interceptor drones; gusts above 10 m/s degrade net capture.",
     vec(weather=0.6, jamming=0.4)),
    # --- charlie: hardware --------------------------------------------------
    ("charlie_hardware.pdf", 0, "Battery capacity table: TB60 pairs deliver 55 minutes hover time at sea level.",
     vec(battery=1.0)),
    # THE TRAP: keyword-rich, but its vector is nowhere near a weather query.
    ("charlie_hardware.pdf", 1, "Matrice 300 RTK service ceiling and operating limit: 7000 m above sea level.",
     vec(battery=1.0)),
    ("charlie_hardware.pdf", 2, "Remote controller frequency bands: 2.4 GHz and 5.8 GHz, transmission range 15 km.",
     vec(jamming=0.5, airspace=0.5)),
    ("charlie_hardware.pdf", 3, "Warranty and service terms apply to registered operators only.",
     vec(battery=0.2, airspace=0.1)),
]

# The keyword-only chunk, named so tests read clearly.
TRAP = ("charlie_hardware.pdf", 1)
