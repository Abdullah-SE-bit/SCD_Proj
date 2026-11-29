"""Spherical k-means over embeddings: points join the centre they point closest to (cosine similarity).

Seeded, so the same points in the same order always give the same labels. Standard library only; a few thousand
384-number vectors take about a minute on one core.
"""

import math
import random
from array import array
from collections.abc import Sequence

Vector = array  # of doubles: an eighth of the memory of a list of floats

RESTARTS, ROUNDS = 3, 50


def normalised(values: Sequence[float]) -> Vector:
    length = math.sqrt(math.sumprod(values, values))
    return array("d", [v / length for v in values] if length else values)


def seeds(points: list[Vector], k: int, rng: random.Random) -> list[Vector]:
    """k-means++: each next centre is drawn with preference for points far from the centres chosen so far."""
    centres = [points[rng.randrange(len(points))]]
    nearest = [math.sumprod(p, centres[0]) for p in points]
    while len(centres) < k:
        weights = [max(0.0, 1.0 - similarity) ** 2 for similarity in nearest]
        chosen = rng.choices(points, weights)[0] if any(weights) else points[rng.randrange(len(points))]
        centres.append(chosen)
        nearest = [max(old, math.sumprod(p, chosen)) for old, p in zip(nearest, points, strict=True)]
    return centres


def run(points: list[Vector], k: int, rng: random.Random) -> tuple[float, list[int]]:
    """One start: (total similarity of the points to their centres, label per point)."""
    centres = seeds(points, k, rng)
    labels: list[int] = []
    total = 0.0
    for _ in range(ROUNDS):
        found, fit = [], []
        for point in points:
            similarities = [math.sumprod(point, centre) for centre in centres]
            best = max(similarities)
            found.append(similarities.index(best))
            fit.append(best)
        total = math.fsum(fit)
        settled = labels and sum(a != b for a, b in zip(found, labels, strict=True)) <= len(points) // 1000
        labels = found
        if settled:  # at most one point in a thousand still moving
            break
        members: list[list[Vector]] = [[] for _ in range(k)]
        for point, label in zip(points, labels, strict=True):
            members[label].append(point)
        # An emptied centre moves to the point that fits its own centre worst.
        centres = [normalised([sum(column) for column in zip(*group, strict=True)]) if group
                   else points[fit.index(min(fit))] for group in members]
    return total, labels


def kmeans(vectors: Sequence[Sequence[float]], k: int, seed: int = 0) -> list[int]:
    """A cluster label for each vector, the best of a few seeded starts."""
    points = [normalised(v) for v in vectors]
    k = min(k, len(points))
    if k < 1:
        return []
    starts = (run(points, k, random.Random(seed + start)) for start in range(RESTARTS))  # nosec B311 - not secrets
    return max(starts, key=lambda result: result[0])[1]
