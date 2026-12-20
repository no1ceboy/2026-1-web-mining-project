"""Map unmatched DeBERTa terms using the existing project taxonomy."""

from __future__ import annotations

from collections import Counter
from functools import lru_cache
from importlib.util import find_spec
import math

import torch

from .opinion_representation import TOKENS


def load_minilm(*, allow_download=False):
    """Use the installed library and opt in to fetching model weights when requested."""
    package = find_spec("sentence_transformers") is not None
    status = {"sentence_transformers_installed": package, "minilm_loaded": False,
              "download_allowed": allow_download}
    if not package:
        return None, status
    try:
        from sentence_transformers import SentenceTransformer
        model = SentenceTransformer(
            "sentence-transformers/all-MiniLM-L6-v2", local_files_only=not allow_download, device="cpu",
        )
    except (ImportError, OSError, RuntimeError, ValueError) as error:
        status["load_error_type"] = type(error).__name__
        return None, status
    status["minilm_loaded"] = True
    return model, status


def ngrams(text):
    words = TOKENS.findall(text.lower())
    counts = Counter("w:" + word for word in words)
    counts.update("b:" + " ".join(pair) for pair in zip(words, words[1:]))
    for word in words:
        padded = f" {word} "
        for width in range(3, 6):
            counts.update("c:" + padded[i:i + width] for i in range(len(padded) - width + 1))
    return counts


class SemanticMapper:
    def __init__(self, taxonomy, model=None):
        self.model = model
        self.aspects = tuple(sorted(taxonomy))
        descriptions = [
            f"{aspect.replace('_', ' ')} {taxonomy[aspect]['definition']} "
            + " ".join(taxonomy[aspect]["terms"])
            for aspect in self.aspects
        ]
        if model is not None:
            self.dense = model.encode(descriptions, normalize_embeddings=True, convert_to_tensor=True)
        else:
            docs = [ngrams(text) for text in descriptions]
            df = Counter(term for doc in docs for term in doc)
            self.idf = {term: 1 + math.log((1 + len(docs)) / (1 + count)) for term, count in df.items()}
            self.unknown_idf = 1 + math.log(1 + len(docs))
            self.sparse = [self._unit(doc) for doc in docs]

    def _unit(self, counts):
        weighted = {
            term: (1 + math.log(count)) * self.idf.get(term, self.unknown_idf)
            * (0.5 if term.startswith("c:") else 1.0)
            for term, count in counts.items()
        }
        norm = math.sqrt(sum(value * value for value in weighted.values()))
        return {term: value / norm for term, value in weighted.items()}

    def _best(self, similarities):
        index = max(range(len(self.aspects)), key=lambda i: similarities[i])
        return self.aspects[index], float(similarities[index])

    def similarities(self, rows):
        terms = sorted({
            row["term"].strip().lower() for row in rows if not row["categories"] and row["term"].strip()
        })
        if self.model is not None and terms:
            queries = self.model.encode(terms, normalize_embeddings=True, convert_to_tensor=True)
            return {term: self._best(scores) for term, scores in zip(terms, (queries @ self.dense.T).tolist())}
        return {term: self._lexical_match(term) for term in terms}

    @lru_cache(maxsize=8192)
    def _lexical_match(self, term):
        query = self._unit(ngrams(term))
        return self._best([sum(weight * doc.get(key, 0) for key, weight in query.items()) for doc in self.sparse])


def map_terms(rows, similarities, threshold, aspects):
    """Preserve exact matches, omit ambiguous matches and conditionally rescue unmatched terms."""
    mapped = []
    counts = Counter({"raw": len(rows), "exact": 0, "rescued": 0, "ambiguous": 0, "unmatched": 0})
    by_aspect = Counter({aspect: 0 for aspect in aspects})
    rescued_by_aspect = by_aspect.copy()
    for row in rows:
        categories = row["categories"]
        if len(categories) == 1 and categories[0] in aspects:
            aspect = categories[0]
            counts["exact"] += 1
        elif categories:
            counts["ambiguous"] += 1
            continue
        else:
            candidate = similarities.get(row["term"].strip().lower())
            if candidate is None or candidate[1] < threshold:
                counts["unmatched"] += 1
                continue
            aspect = candidate[0]
            counts["rescued"] += 1
            rescued_by_aspect[aspect] += 1
        by_aspect[aspect] += 1
        mapped.append({"review_id": row["review_id"], "aspect": aspect, "sentiment": row["sentiment"]})
    exact = counts["exact"]
    raw = counts["raw"]
    return mapped, dict(counts) | {
        "exact_coverage": exact / raw if raw else 0,
        "mapping_coverage": len(mapped) / raw if raw else 0,
        "terms_by_aspect": dict(by_aspect), "rescued_by_aspect": dict(rescued_by_aspect),
    }


def dense_content_vectors(reviews, catalogue, model):
    """Average normalized embeddings of each game's review chunks."""
    owners, chunks = [], []
    for row in reviews.values():
        item = row["item_id"]
        if item not in catalogue:
            continue
        words = row["text"].split()
        for start in range(0, len(words), 100):
            owners.append(item)
            chunks.append(" ".join(words[start:start + 100]))
    if not chunks:
        return {}
    embeddings = model.encode(chunks, normalize_embeddings=True, convert_to_tensor=True)
    sums, counts = {}, Counter(owners)
    for item, embedding in zip(owners, embeddings):
        if item not in sums:
            sums[item] = torch.zeros_like(embedding)
        sums[item] += embedding
    return {item: vector / counts[item] for item, vector in sums.items()}
