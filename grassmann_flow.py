"""Grassmannian flow analysis for sequential context features.

The analyzer operates on feature vectors as points in projective space Gr(1, n).
Adjacent pairs define local 2-planes; changes between those planes are measured
with principal angles on Gr(2, n). Text hashing is an explicitly marked fallback,
not a semantic embedding or a probability estimate.

No external numerical dependency is required.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import blake2b
import math
import re
from typing import Any, Mapping, Sequence


_EPS = 1e-12
_TOKEN_RE = re.compile(r"\w+", re.UNICODE)


@dataclass(frozen=True)
class FlowPoint:
    vector: tuple[float, ...]
    source: str
    label: str = ""


class GrassmannFlowAnalyzer:
    """Analyze the geometric flow of a sequence of contextual feature vectors.

    curvature, torsion, and stability are normalized geometric descriptors.
    They are not probabilities, diagnoses, legal findings, or measures of truth.
    """

    def __init__(self, dimensions: int = 64) -> None:
        if dimensions < 8:
            raise ValueError("dimensions must be at least 8")
        self.dimensions = dimensions

    def _hashed_features(self, item: Mapping[str, Any]) -> FlowPoint:
        text = str(item.get("text", "") or "")
        emotion = str(item.get("emotion", "neutral") or "neutral").lower()
        intensity = item.get("intensity", 0.5)
        try:
            intensity = float(intensity)
        except (TypeError, ValueError):
            intensity = 0.5
        intensity = min(1.0, max(0.0, intensity))

        vector = [0.0] * self.dimensions
        tokens = _TOKEN_RE.findall(text.lower())
        for token in tokens:
            digest = blake2b(token.encode("utf-8"), digest_size=8).digest()
            slot = int.from_bytes(digest[:4], "big") % self.dimensions
            sign = 1.0 if digest[4] & 1 else -1.0
            vector[slot] += sign

        emotion_slot = int.from_bytes(blake2b(emotion.encode(), digest_size=4).digest(), "big") % 4
        vector[-8 + emotion_slot] += 1.0
        vector[-4] += intensity
        vector[-3] += min(len(tokens), 100) / 100.0
        vector[-2] += min(text.count("?"), 5) / 5.0
        vector[-1] += min(text.count("!"), 5) / 5.0
        return FlowPoint(tuple(vector), "heuristic_text_features", emotion)

    def _point(self, item: Mapping[str, Any]) -> FlowPoint:
        supplied = item.get("features", item.get("feature_vector"))
        if supplied is not None:
            try:
                vector = tuple(float(value) for value in supplied)
            except (TypeError, ValueError):
                vector = ()
            if len(vector) >= 2 and all(math.isfinite(value) for value in vector):
                return FlowPoint(vector, "explicit_feature_vector", str(item.get("emotion", "")))
        return self._hashed_features(item)

    @staticmethod
    def _normalize(vector: Sequence[float]) -> tuple[float, ...] | None:
        norm = math.sqrt(sum(value * value for value in vector))
        if norm <= _EPS:
            return None
        return tuple(value / norm for value in vector)

    @staticmethod
    def _dot(a: Sequence[float], b: Sequence[float]) -> float:
        return sum(x * y for x, y in zip(a, b))

    @staticmethod
    def _line_angle(a: Sequence[float], b: Sequence[float]) -> float:
        cosine = min(1.0, max(0.0, abs(GrassmannFlowAnalyzer._dot(a, b))))
        return math.acos(cosine)

    @staticmethod
    def _orthonormal_pair(a: Sequence[float], b: Sequence[float]):
        qa = GrassmannFlowAnalyzer._normalize(a)
        if qa is None:
            return None
        projection = GrassmannFlowAnalyzer._dot(qa, b)
        residual = tuple(y - projection * x for x, y in zip(qa, b))
        qb = GrassmannFlowAnalyzer._normalize(residual)
        if qb is None:
            return None
        return qa, qb

    @staticmethod
    def _principal_angles(plane_a, plane_b) -> tuple[float, float]:
        a1, a2 = plane_a
        b1, b2 = plane_b
        m00 = GrassmannFlowAnalyzer._dot(a1, b1)
        m01 = GrassmannFlowAnalyzer._dot(a1, b2)
        m10 = GrassmannFlowAnalyzer._dot(a2, b1)
        m11 = GrassmannFlowAnalyzer._dot(a2, b2)
        g00 = m00 * m00 + m10 * m10
        g01 = m00 * m01 + m10 * m11
        g11 = m01 * m01 + m11 * m11
        trace = g00 + g11
        determinant = max(0.0, g00 * g11 - g01 * g01)
        discriminant = math.sqrt(max(0.0, trace * trace - 4.0 * determinant))
        eigen1 = min(1.0, max(0.0, (trace + discriminant) / 2.0))
        eigen2 = min(1.0, max(0.0, (trace - discriminant) / 2.0))
        return math.acos(math.sqrt(eigen1)), math.acos(math.sqrt(eigen2))

    def analyze_emotional_flow(self, sequence: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
        points = [self._point(item) for item in sequence]
        valid = [point for point in points if self._normalize(point.vector) is not None]
        if not valid:
            return {
                "curvature": 0.0, "torsion": 0.0, "stability": 0.0,
                "sample_count": len(sequence), "valid_sample_count": 0,
                "feature_source": "none", "data_quality": "insufficient",
                "principal_angles": [], "metric": "grassmann_projective_flow",
                "interpretation_limit": "No non-zero feature vectors were available.",
            }

        vectors = [self._normalize(point.vector) for point in valid]
        dimension = len(vectors[0])
        if any(len(vector) != dimension for vector in vectors):
            raise ValueError("All feature vectors in a flow must have equal dimensions")

        line_steps = [self._line_angle(a, b) for a, b in zip(vectors, vectors[1:])]
        stability = 1.0 - (sum(line_steps) / len(line_steps)) / (math.pi / 2.0) if line_steps else 0.0
        stability = min(1.0, max(0.0, stability))

        planes = []
        for a, b in zip(vectors, vectors[1:]):
            plane = self._orthonormal_pair(a, b)
            if plane is not None:
                planes.append(plane)

        principal = []
        for plane_a, plane_b in zip(planes, planes[1:]):
            principal.extend(self._principal_angles(plane_a, plane_b))

        if principal:
            curvature = sum(principal) / len(principal) / (math.pi / 2.0)
            pairs = len(principal) // 2
            torsion = sum(abs(principal[i] - principal[i + 1]) for i in range(0, len(principal) - 1, 2))
            torsion = (torsion / pairs) / (math.pi / 2.0) if pairs else 0.0
        else:
            curvature = (sum(line_steps) / len(line_steps) / (math.pi / 2.0)) if line_steps else 0.0
            torsion = 0.0

        sources = {point.source for point in valid}
        feature_source = next(iter(sources)) if len(sources) == 1 else "mixed"
        data_quality = (
            "explicit" if sources == {"explicit_feature_vector"}
            else "heuristic" if sources == {"heuristic_text_features"}
            else "mixed"
        )
        return {
            "curvature": min(1.0, max(0.0, curvature)),
            "torsion": min(1.0, max(0.0, torsion)),
            "stability": stability,
            "sample_count": len(sequence),
            "valid_sample_count": len(valid),
            "feature_source": feature_source,
            "data_quality": data_quality,
            "principal_angles": [round(value, 8) for value in principal],
            "line_step_angles": [round(value, 8) for value in line_steps],
            "metric": "grassmann_projective_flow",
            "interpretation_limit": (
                "Geometric descriptors of supplied features only; not semantic understanding, "
                "emotion detection, probability, causality, or a legal conclusion."
            ),
        }
