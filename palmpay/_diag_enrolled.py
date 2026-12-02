"""Measure separation between the ACTUAL enrolled palm templates."""
import itertools
import numpy as np

import config
from palmpay.database import Database
from palmpay import matcher

db = Database()
enrolled = db.get_all_embeddings()
print("enrolled users:", len(enrolled))
for uid, name, emb in enrolled:
    print("  id=%s name=%r norm=%.3f dim=%d" % (uid, name, float(np.linalg.norm(emb)), emb.shape[0]))

if len(enrolled) >= 2:
    print("\nPairwise cosine similarity between DIFFERENT enrolled palms (want LOW):")
    worst = 0.0
    for (i, ni, ei), (j, nj, ej) in itertools.combinations(enrolled, 2):
        s = matcher.cosine_similarity(ei, ej)
        worst = max(worst, s)
        flag = "  <-- COLLIDES (>= threshold)" if s >= config.MATCH_THRESHOLD else ""
        print("  %r vs %r: %.1f%%%s" % (ni, nj, s * 100, flag))
    print("\nworst-case different-palm similarity: %.1f%%  (threshold %.0f%%)"
          % (worst * 100, config.MATCH_THRESHOLD * 100))
    if worst >= config.MATCH_THRESHOLD:
        print("=> These templates are too close: a scan can resolve to the wrong person.")
    else:
        print("=> Templates are separated above the threshold; collisions should be rare.")
else:
    print("Need at least 2 enrolled users to measure collisions.")
