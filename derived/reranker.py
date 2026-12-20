"""Qwen3 local cross-encoder reranking for the pilot retrieval service."""
from __future__ import annotations

from pathlib import Path
import gc
import json

from pipeline import HERE

MODEL_DIR = HERE / "models" / "qwen3-reranker-0.6b"


class Reranker:
    def __init__(self):
        self.model = None
        self.tokenizer = None
        self.score_cache = {}

    def release(self):
        """Drop CPU model weights after retrieval in low-memory runs."""
        self.model = None
        self.tokenizer = None
        gc.collect()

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
        if not self.available:
            return items, "unavailable_unreranked_pilot"
        if self.model is None:
            import torch
            from transformers import AutoModelForCausalLM, AutoTokenizer
            torch.set_num_threads(min(4, torch.get_num_threads()))
            self.tokenizer = AutoTokenizer.from_pretrained(str(MODEL_DIR), padding_side="left")
            self.tokenizer.pad_token = self.tokenizer.eos_token
            self.model = AutoModelForCausalLM.from_pretrained(str(MODEL_DIR),
                dtype=torch.float32).to("cpu").eval()
        head = items[:limit]
        missing = {}
        for item in head:
            key = (query, item["id"])
            if key not in self.score_cache:
                missing[key] = item["text"]
        if missing:
            new_scores = self.score(query, list(missing.values()))
            self.score_cache.update(zip(missing, new_scores))
        scores = [self.score_cache[(query, item["id"])] for item in head]
        if len(self.score_cache) > 2000:
            self.score_cache = {(query, item["id"]): score for item, score in zip(head, scores)}
        reranked = sorted(zip(head, scores), key=lambda pair: -float(pair[1]))
        return [{**item, "rerank_score": float(score)} for item, score in reranked] + items[limit:], \
            "Qwen3-Reranker-0.6B@52857768_top20_cpu"

    def score(self, query: str, documents: list[str]) -> list[float]:
        import torch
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
        scores = []
        for start in range(0, len(documents), 2):
            sequences = []
            for document in documents[start:start+2]:
                body = f"<Instruct>: {instruction}\n<Query>: {query}\n<Document>: {document}"
                ids = self.tokenizer.encode(body, add_special_tokens=False, truncation=True,
                                            max_length=max_body)
                sequences.append(prefix_ids + ids + suffix_ids)
            batch = self.tokenizer.pad({"input_ids": sequences}, padding=True,
                                       return_tensors="pt")
            with torch.no_grad():
                logits = self.model(**batch).logits[:, -1, [no_id, yes_id]]
                probabilities = torch.softmax(logits.float(), dim=1)[:, 1]
            scores.extend(float(x) for x in probabilities)
        return scores
