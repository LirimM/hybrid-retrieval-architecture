"""Score passages in a separate process so CPU model memory exits before generation."""
from __future__ import annotations

import json
import sys

from reranker import Reranker


def main():
    request = json.load(sys.stdin)
    reranker = Reranker()
    prepared = reranker.prepare(request["query"], request["documents"])
    scores = reranker.score_prepared(prepared)
    print(json.dumps(scores, allow_nan=False), flush=True)


if __name__ == "__main__":
    main()
