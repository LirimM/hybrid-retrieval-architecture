"""Qwen3 local cross-encoder reranking for the pilot retrieval service."""
from __future__ import annotations

from pathlib import Path
import gc
import json
import math
import os
import subprocess
import sys
import tempfile
import threading
import time

from pipeline import HERE, LOW_MEMORY
from memory_status import available_physical_bytes

MODEL_DIR = HERE / "models" / "qwen3-reranker-0.6b"


class Reranker:
    def __init__(self):
        self.model = None
        self.tokenizer = None
        self.score_cache = {}
        self._lock = threading.RLock()

    def release(self):
        """Drop CPU model weights after retrieval in low-memory runs."""
        self.model = None
        self.tokenizer = None
        gc.collect()

    def clear_cache(self):
        with self._lock:
            self.score_cache.clear()

    def load_tokenizer(self):
        if self.tokenizer is not None:
            return
        from transformers import AutoTokenizer
        self.tokenizer = AutoTokenizer.from_pretrained(str(MODEL_DIR), padding_side="left")
        self.tokenizer.pad_token = self.tokenizer.eos_token

    def load_model(self):
        if self.model is not None:
            return
        import torch
        from transformers import AutoModelForCausalLM
        torch.set_num_threads(min(4, torch.get_num_threads()))
        self.load_tokenizer()
        self.model = AutoModelForCausalLM.from_pretrained(str(MODEL_DIR),
            dtype=torch.float32).to("cpu").eval()

    def score_isolated(self, query: str, documents: list[str]) -> list[float]:
        command = [sys.executable, str(HERE / "reranker_worker.py")]
        with tempfile.TemporaryFile(mode="w+t", encoding="utf-8", dir=HERE / "artifacts") as errors:
            with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=errors, text=True, encoding="utf-8",
                                  creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0) as worker:
                try:
                    # ASCII JSON survives Windows child stdin code pages while
                    # preserving the exact Unicode text after json.load().
                    json.dump({"query": query, "documents": documents}, worker.stdin, ensure_ascii=True)
                    worker.stdin.close()
                    worker.stdin = None
                    while worker.poll() is None:
                        free_gib = available_physical_bytes() / 2**30
                        if free_gib < 2.0:
                            worker.kill()
                            raise MemoryError(f"Stopped reranker worker with only {free_gib:.2f} GiB free RAM")
                        time.sleep(0.2)
                    output = worker.stdout.read()
                finally:
                    if worker.poll() is None:
                        worker.kill()
            if worker.returncode:
                errors.seek(0)
                raise RuntimeError(f"Reranker worker failed: {errors.read()[-4000:]}")
        scores = json.loads(output)
        if (not isinstance(scores, list) or len(scores) != len(documents) or
                not all(isinstance(value, (int, float)) and math.isfinite(value) for value in scores)):
            raise ValueError("Reranker worker returned invalid scores")
        return scores

    @property
    def available(self) -> bool:
        weights = MODEL_DIR / "model.safetensors"
        marker = MODEL_DIR / "download_complete.json"
        if not weights.exists() or not marker.exists():
            return False
        from model_selection import load_lock
        lock = load_lock()["reranker"]
        complete = json.loads(marker.read_text(encoding="utf-8"))
        return all(complete.get(k) == lock[k] for k in ("repo", "revision")) and \
            complete.get("model_bytes") == weights.stat().st_size

    def rerank(self, query: str, items: list[dict], limit: int = 20) -> tuple[list[dict], str]:
        # The performance runner may submit two API requests at once. Keep the
        # shared tokenizer/model and score cache consistent across requests.
        with self._lock:
            return self._rerank(query, items, limit)

    def _rerank(self, query: str, items: list[dict], limit: int = 20) -> tuple[list[dict], str]:
        if not self.available:
            return items, "unavailable_unreranked_pilot"
        if not LOW_MEMORY:
            self.load_model()
        head = items[:limit]
        missing = {}
        for item in head:
            key = (query, item["id"])
            if key not in self.score_cache:
                missing[key] = item["text"]
        if missing:
            new_scores = (self.score_isolated(query, list(missing.values())) if LOW_MEMORY else
                          self.score(query, list(missing.values())))
            self.score_cache.update(zip(missing, new_scores))
        scores = [self.score_cache[(query, item["id"])] for item in head]
        if len(self.score_cache) > 2000:
            self.score_cache = {(query, item["id"]): score for item, score in zip(head, scores)}
        reranked = sorted(zip(head, scores), key=lambda pair: -float(pair[1]))
        return [{**item, "rerank_score": float(score)} for item, score in reranked] + items[limit:], \
            "Qwen3-Reranker-0.6B@52857768_top20_cpu"

    def prepare(self, query: str, documents: list[str]):
        self.load_tokenizer()
        instruction = "Given a legal research question, retrieve passages that answer it accurately"
        prefix = ("<|im_start|>system\nJudge whether the Document meets the requirements based on "
                  "the Query and the Instruct provided. Note that the answer can only be "
                  '"yes" or "no".<|im_end|>\n<|im_start|>user\n')
        suffix = "<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"
        prefix_ids = self.tokenizer.encode(prefix, add_special_tokens=False)
        suffix_ids = self.tokenizer.encode(suffix, add_special_tokens=False)
        max_body = 1024 - len(prefix_ids) - len(suffix_ids)
        yes_id = self.tokenizer.convert_tokens_to_ids("yes")
        no_id = self.tokenizer.convert_tokens_to_ids("no")
        batch_size = 1 if LOW_MEMORY else 2
        sequences = []
        for document in documents:
            body = f"<Instruct>: {instruction}\n<Query>: {query}\n<Document>: {document}"
            ids = self.tokenizer.encode(body, add_special_tokens=False, truncation=True,
                                        max_length=max_body)
            sequences.append(prefix_ids + ids + suffix_ids)
        batches = [self.tokenizer.pad({"input_ids": sequences[start:start+batch_size]},
                                      padding=True, return_tensors="pt")
                   for start in range(0, len(sequences), batch_size)]
        return batches, yes_id, no_id

    def score_prepared(self, prepared) -> list[float]:
        import torch
        self.load_model()
        batches, yes_id, no_id = prepared
        scores = []
        for batch in batches:
            with torch.no_grad():
                logits = self.model(**batch).logits[:, -1, [no_id, yes_id]]
                probabilities = torch.softmax(logits.float(), dim=1)[:, 1]
            scores.extend(float(x) for x in probabilities)
        return scores

    def score(self, query: str, documents: list[str]) -> list[float]:
        return self.score_prepared(self.prepare(query, documents))
