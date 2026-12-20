"""Cutoff-safe community and individual representations for ranking."""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
import json
import math
import re

import torch

from .weighted_history import SECONDS_PER_YEAR

TOKENS = re.compile(r"[a-z0-9]+(?:['’][a-z]+)?", re.IGNORECASE)
CUTOFFS = {"validation": 1704067200, "test": 1735689600}


def target_review_ids(dataset):
    """Create an exclusion set. Target text, interactions and labels are never needed."""
    excluded = set()
    for split_name in CUTOFFS:
        with (dataset / f"{split_name}_targets.jsonl").open(encoding="utf-8") as stream:
            excluded.update(str(json.loads(line)["review_id"]) for line in stream if line.strip())
    return frozenset(excluded)


def before_cutoff(value, cutoff):
    return type(value) in (int, float) and math.isfinite(value) and value < cutoff


def eligible_reviews(history, cutoff, excluded_ids):
    """Require explicit pre-cutoff text availability, including for short reviews."""
    if not math.isfinite(cutoff):
        raise ValueError("Expected a finite UTC cutoff")
    return {
        str(row["review_id"]): row for row in history
        if str(row["review_id"]) not in excluded_ids
        and before_cutoff(row.get("timestamp"), cutoff)
        and before_cutoff(row.get("text_available_after_utc"), cutoff)
        and isinstance(row.get("text"), str) and row["text"].strip()
    }


def history_edges(history, cutoff, excluded_ids, gamma):
    """Keep one latest interaction per user, item and polarity for centroid weighting."""
    latest = {}
    for row in history:
        timestamp = row["timestamp"]
        if str(row["review_id"]) in excluded_ids or not (
            before_cutoff(timestamp, cutoff) and before_cutoff(row.get("available_after_utc"), cutoff)
        ):
            continue
        key = row["user_id"], row["item_id"], row["positive_interaction"]
        latest[key] = max(timestamp, latest.get(key, timestamp))
    positive, negative = defaultdict(dict), defaultdict(dict)
    for (user, item, liked), timestamp in sorted(latest.items()):
        if not liked and (user, item, True) in latest:
            continue
        bucket = positive if liked else negative
        bucket[user][item] = math.exp(-gamma * (cutoff - timestamp) / SECONDS_PER_YEAR)
    return positive, negative


def centroid(weights, vectors):
    present = [(weight, vectors[item]) for item, weight in weights.items() if item in vectors]
    if not present:
        return None
    total = sum(weight for weight, _ in present)
    return sum(weight * vector for weight, vector in present) / total


def cosine(left, right):
    if left is None or right is None:
        return None
    norm = float(torch.linalg.vector_norm(left) * torch.linalg.vector_norm(right))
    return max(-1.0, min(1.0, float(left @ right) / norm)) if norm > 1e-12 else None


@dataclass(frozen=True)
class AspectProfiles:
    item_net: dict
    item_dual: dict
    item_counts: Counter
    user_net: dict
    user_dual: dict
    user_counts: Counter


def aspect_profiles(reviews, predictions, aspects, shrinkage):
    """Merge repeats within a review before counting evidence across reviews."""
    positions = {aspect: index for index, aspect in enumerate(aspects)}
    sentiments = {"positive", "negative", "neutral", "mixed"}
    mentions = defaultdict(set)
    for row in predictions:
        key = str(row["review_id"]), row["aspect"]
        if key[0] in reviews and key[1] in positions and row["sentiment"] in sentiments:
            mentions[key].add(row["sentiment"])

    item_values, user_values = {}, {}
    for (review_id, aspect), values in sorted(mentions.items()):
        review = reviews[review_id]
        praise = "positive" in values or "mixed" in values
        complaint = "negative" in values or "mixed" in values
        mass = max(1, int(praise) + int(complaint))
        column = positions[aspect]
        contribution = torch.tensor([praise / mass, complaint / mass, 1.0], dtype=torch.float64)
        for bucket, key in ((item_values, review["item_id"]), (user_values, review["user_id"])):
            if key not in bucket:
                bucket[key] = torch.zeros((3, len(aspects)), dtype=torch.float64)
            bucket[key][:, column] += contribution

    def vectors(bucket):
        dual = {}
        net = {}
        for key, values in bucket.items():
            praise, complaint = values[:2] / (values[2] + shrinkage)
            dual[key] = torch.cat((praise, complaint))
            net[key] = praise - complaint
        return net, dual

    opinion_ids = sorted({review_id for review_id, _ in mentions})
    return AspectProfiles(
        *vectors(item_values), Counter(reviews[r]["item_id"] for r in opinion_ids),
        *vectors(user_values), Counter(reviews[r]["user_id"] for r in opinion_ids),
    )


def aspect_features(split, profiles, positive, negative, *, dual, negative_weight, own_prior, own_cap):
    items = profiles.item_dual if dual else profiles.item_net
    own_vectors = profiles.user_dual if dual else profiles.user_net
    quality = {item: (float(vector.mean()) + 1) / 2 for item, vector in profiles.item_net.items()}
    for user, candidates in sorted(split.candidates_by_user.items()):
        liked = centroid(positive.get(user, {}), items)
        disliked = centroid(negative.get(user, {}), items)
        own_count = profiles.user_counts[user]
        eta = min(own_cap, own_count / (own_count + own_prior))
        if liked is None:
            user_vector = eta * own_vectors[user] if own_count else None
        else:
            history = liked if disliked is None else liked - negative_weight * disliked
            user_vector = (1 - eta) * history
            if own_count:
                user_vector = user_vector + eta * own_vectors[user]
        for item in candidates:
            item_vector = items.get(item)
            sim = cosine(user_vector, item_vector)
            item_quality = quality.get(item)
            yield {
                "user_id": user, "item_id": item, "split": split.name,
                "aspect_cosine_sim": sim,
                "aspect_dot": float(user_vector @ item_vector) if sim is not None else None,
                "aspect_residual_score": (sim + 1) / 2 - item_quality if sim is not None else None,
                "item_aspect_quality": item_quality,
                "item_review_support": math.log1p(profiles.item_counts[item]),
                "user_own_review_count": own_count, "has_own_opinion": bool(own_count),
            }


def content_vectors(reviews, catalogue, dimensions):
    """Smoothed word TF-IDF and exact truncated SVD through the item Gram matrix."""
    items = sorted(catalogue)
    documents = {item: Counter() for item in items}
    for row in reviews.values():
        document = documents.get(row["item_id"])
        if document is None:
            continue
        words = TOKENS.findall(row["text"].lower())
        document.update(words)
        document.update(" ".join(pair) for pair in zip(words, words[1:]))

    df = Counter(term for doc in documents.values() for term in doc)
    terms = {term: index for index, term in enumerate(sorted(df))}
    row_index, col_index, weights = [], [], []
    for index, item in enumerate(items):
        weighted = [
            (terms[term], (1 + math.log(count)) * (1 + math.log((len(items) + 1) / (df[term] + 1))))
            for term, count in sorted(documents[item].items())
        ]
        norm = math.sqrt(sum(weight * weight for _, weight in weighted))
        for col, weight in weighted:
            row_index.append(index)
            col_index.append(col)
            weights.append(weight / norm)
    if not weights:
        return {dimension: {} for dimension in dimensions}
    matrix = torch.sparse_coo_tensor(
        [row_index, col_index], weights, size=(len(items), len(terms)), dtype=torch.float64,
    ).coalesce()
    # Compute X @ X.T from term rows to avoid allocating a dense item/term matrix.
    gram = torch.sparse.mm(matrix, matrix.T.coalesce()).to_dense()
    eigenvalues, eigenvectors = torch.linalg.eigh(gram)
    values = eigenvalues.flip(0)
    axes = eigenvectors.flip(1) * values.clamp_min(0).sqrt()
    rank = int((values > 1e-12).sum())
    return {
        dimension: {
            item: axes[index, :min(dimension, rank)].clone()
            for index, item in enumerate(items) if documents[item]
        }
        for dimension in dimensions
    }


def content_features(split, items, positive, negative):
    for user, candidates in sorted(split.candidates_by_user.items()):
        liked = centroid(positive.get(user, {}), items)
        dislike_weights = negative.get(user, {})
        disliked = centroid(dislike_weights, items)
        for item in candidates:
            target = items.get(item)
            yield {
                "user_id": user, "item_id": item, "split": split.name,
                "content_sim_pos": cosine(liked, target),
                "content_sim_neg": cosine(disliked, target) if dislike_weights else 0.0,
            }


def coverage(rows, field, candidates_by_user):
    expected = {(user, item) for user, items in candidates_by_user.items() for item in items}
    pairs = {(row["user_id"], row["item_id"]): row[field] for row in rows}
    if len(pairs) != len(rows) or pairs.keys() != expected:
        raise ValueError("Features must contain each evaluation candidate exactly once")
    measured = {pair for pair, value in pairs.items() if value is not None}
    return {
        "users": len({user for user, _ in measured}), "total_users": len(candidates_by_user),
        "pairs": len(measured), "total_pairs": len(expected),
    }
