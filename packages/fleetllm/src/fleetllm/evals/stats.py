"""Pure Layer 1 repeatability and inter-rater agreement statistics."""

from __future__ import annotations

import math
import re
from collections.abc import Collection, Sequence
from itertools import combinations

_STOPWORDS: frozenset[str] = frozenset({
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "has", "have",
    "in", "is", "it", "its", "of", "on", "or", "the", "their", "this", "to", "with",
})


def pairwise_agreement(groups: Sequence[Sequence[str]]) -> float | None:
    """Proportion of within-group unordered pairs that agree exactly."""
    pairs = [pair for labels in groups for pair in combinations(labels, 2)]
    return sum(a == b for a, b in pairs) / len(pairs) if pairs else None


def extreme_flip_count(
    groups: Sequence[Sequence[str]],
    *,
    low: Collection[str],
    high: Collection[str],
) -> int:
    """Count groups exhibiting both a ``low`` label and a ``high`` label (case-insensitive)."""
    low_set = {item.casefold() for item in low}
    high_set = {item.casefold() for item in high}
    flips = 0
    for labels in groups:
        norm = {label.casefold() for label in labels}
        if (norm & low_set) and (norm & high_set):
            flips += 1
    return flips


def ordinal_krippendorff_alpha(groups: Sequence[Sequence[int]]) -> float | None:
    """Exact Krippendorff's alpha with ordinal distance across item x repeat units.

    Returns 0.0 on degenerate constant output (zero expected disagreement) so an always-same
    classifier cannot falsely pass an agreement bar.
    """
    units = [list(g) for g in groups if len(g) >= 2]
    if not units:
        return None
    all_values = [v for unit in units for v in unit]
    n_total = len(all_values)
    distinct = sorted(set(all_values))
    if len(distinct) == 1:
        return 0.0

    counts = {v: all_values.count(v) for v in distinct}

    def delta_sq(a: int, b: int) -> float:
        if a == b:
            return 0.0
        lo, hi = (a, b) if a < b else (b, a)
        between = sum(counts[v] for v in distinct if lo <= v <= hi)
        diff = between - (counts[lo] + counts[hi]) / 2.0
        return diff * diff

    do_num = sum(sum(delta_sq(a, b) for a in u for b in u) / (len(u) - 1) for u in units)
    de_num = sum(counts[a] * counts[b] * delta_sq(a, b) for a in distinct for b in distinct)
    return 1.0 - (do_num / n_total) / (de_num / (n_total * (n_total - 1)))


def within_group_sd(groups: Sequence[Sequence[float]]) -> float | None:
    """Pooled within-group standard deviation across repeated scalar measurements."""
    ss_within = 0.0
    df = 0
    for vals in groups:
        if len(vals) < 2:
            continue
        mean = sum(vals) / len(vals)
        ss_within += sum((x - mean) ** 2 for x in vals)
        df += len(vals) - 1
    return math.sqrt(ss_within / df) if df else None


def icc_one_way(groups: Sequence[Sequence[float]]) -> float | None:
    """One-way random-effects ICC(1,1) across items with >=2 repeat runs."""
    valid = [list(g) for g in groups if len(g) >= 2]
    n_items = len(valid)
    if n_items < 2:
        return None
    k_vals = [len(g) for g in valid]
    n_total = sum(k_vals)
    grand_mean = sum(x for g in valid for x in g) / n_total

    ss_between = sum(len(g) * ((sum(g) / len(g) - grand_mean) ** 2) for g in valid)
    ss_within = sum(sum((x - (sum(g) / len(g))) ** 2 for x in g) for g in valid)

    msb = ss_between / (n_items - 1)
    msw = ss_within / (n_total - n_items)
    k0 = (n_total - sum(k * k for k in k_vals) / n_total) / (n_items - 1)
    denom = msb + (k0 - 1.0) * msw
    return 0.0 if denom <= 0 else (msb - msw) / denom


def _reason_tokens(items: Sequence[str]) -> frozenset[str]:
    tokens = re.findall(r"[a-z0-9]+", " ".join(items).casefold())
    return frozenset(tok for tok in tokens if len(tok) > 2 and tok not in _STOPWORDS)


def reason_overlap(groups: Sequence[Sequence[Sequence[str]]], *, top_k: int = 3) -> float | None:
    """Mean pairwise Jaccard overlap of the tokens in each run's first ``top_k`` reason strings.

    An empty run scores 0.0 against a non-empty one; pairs where both are empty are skipped.
    """
    overlaps: list[float] = []
    for runs in groups:
        token_sets = [_reason_tokens(run[:top_k]) for run in runs]
        for left, right in combinations(token_sets, 2):
            if union := left | right:
                overlaps.append(len(left & right) / len(union))
    return sum(overlaps) / len(overlaps) if overlaps else None
