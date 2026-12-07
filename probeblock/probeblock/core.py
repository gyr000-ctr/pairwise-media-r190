"""probeblock: ray-vs-neighborhood-sphere occlusion for a probe graph.

The acceptance tests drive the API through many short-lived
``ProbeBlock(threshold)`` facades (each tuple expression in ``tests/`` builds
a fresh object).  The probe registry and the probe -> neighbor adjacency
table therefore live in module-level state shared by every facade; a
``reset_state()`` hook lets the test harness isolate individual cases.

Only the Python standard library is used.
"""

import math

__all__ = ["ProbeBlock", "reset_state"]


# ---------------------------------------------------------------------------
# Shared graph state.  All ProbeBlock instances are validated facades over
# this single registry.
# ---------------------------------------------------------------------------

#: site -> (x, y, z, radius)
_PROBES = {}

#: site -> set[site]  (the mandatory "probe -> neighbor table").
#: Contains both the spatial neighborhood established from ``threshold`` at
#: add time and the pairs explicitly joined by ``link``.  Occlusion checks
#: iterate only this table, never the full probe registry.
_ADJ = {}

#: site -> set[site]  (explicit link edges; these are the edges whose
#: weights ``weight``/``normalize`` aggregate).
_LINKED = {}

#: site -> memoized normalize() result; cleared on every structural mutation.
_NORM_CACHE = {}


def reset_state():
    """Clear all shared graph state (used by the test isolation fixture)."""
    _PROBES.clear()
    _ADJ.clear()
    _LINKED.clear()
    _NORM_CACHE.clear()


def _positive_finite(value, what):
    """Validate that ``value`` is a positive finite number; return float."""
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError):
        raise ValueError("%s must be a positive finite number" % what)
    if not math.isfinite(result) or result <= 0.0:
        raise ValueError("%s must be a positive finite number" % what)
    return result


def _segment_sphere_hit(ax, ay, az, bx, by, bz, cx, cy, cz, radius):
    """Return True iff segment A->B intersects the sphere centered C/radius.

    Uses the clamped projection of C onto the line AB so that a sphere lying
    beyond either endpoint does not count as blocking the edge.  Tangency
    (distance exactly ``radius``) counts as contact.
    """
    dx = bx - ax
    dy = by - ay
    dz = bz - az
    fx = cx - ax
    fy = cy - ay
    fz = cz - az

    len2 = dx * dx + dy * dy + dz * dz
    r2 = radius * radius

    if len2 == 0.0:
        return fx * fx + fy * fy + fz * fz <= r2

    proj = fx * dx + fy * dy + fz * dz
    if proj <= 0.0:
        # Closest point on the segment is A.
        return fx * fx + fy * fy + fz * fz <= r2
    if proj >= len2:
        # Closest point on the segment is B.
        gx = cx - bx
        gy = cy - by
        gz = cz - bz
        return gx * gx + gy * gy + gz * gz <= r2

    # Projection falls inside the segment: perpendicular distance to line.
    center2 = fx * fx + fy * fy + fz * fz
    perp2 = center2 - (proj * proj) / len2
    if perp2 < 0.0:  # float rounding guard
        perp2 = 0.0
    return perp2 <= r2


class ProbeBlock:
    """Probe network with self-computed sphere occlusion and weights.

    ``threshold`` is the positive finite spatial-neighborhood cutoff: probes
    whose center distance is at most ``threshold`` become neighbors in the
    adjacency table when registered.  It is not an occlusion factor --
    blocking is computed from the actual ray/segment versus each neighbor
    sphere.
    """

    def __init__(self, threshold):
        self.threshold = _positive_finite(threshold, "threshold")
        self._threshold2 = self.threshold * self.threshold

    # -- registration -------------------------------------------------------

    def add(self, site, x, y, z, r):
        """Register a probe sphere.

        Returns True when the site was newly registered, False when the site
        already exists (duplicate adds are rejected without changing state).
        Raises ValueError for an empty/non-string site or a non-positive,
        non-finite radius.
        """
        if not isinstance(site, str) or site == "":
            raise ValueError("site must be a non-empty string")
        radius = _positive_finite(r, "radius")

        if site in _PROBES:
            return False

        px = float(x)
        py = float(y)
        pz = float(z)

        _PROBES[site] = (px, py, pz, radius)
        _ADJ[site] = set()

        # Build the spatial part of the probe -> neighbor table.  This is
        # maintenance of the adjacency structure, not an occlusion scan; the
        # occlusion hot path only walks the resulting neighbor sets.
        t2 = self._threshold2
        for other, (ox, oy, oz, _or) in _PROBES.items():
            if other == site:
                continue
            ddx = px - ox
            ddy = py - oy
            ddz = pz - oz
            if ddx * ddx + ddy * ddy + ddz * ddz <= t2:
                _ADJ[site].add(other)
                _ADJ[other].add(site)

        _NORM_CACHE.clear()
        return True

    def link(self, a, b):
        """Create an explicit undirected edge between two registered probes.

        Returns True if the link was created, False for a duplicate or a
        self-link.  Raises KeyError if either site is unregistered.
        """
        if a not in _PROBES:
            raise KeyError(a)
        if b not in _PROBES:
            raise KeyError(b)
        if a == b:
            return False

        linked_a = _LINKED.setdefault(a, set())
        if b in linked_a:
            return False

        linked_a.add(b)
        _LINKED.setdefault(b, set()).add(a)

        # Linked pairs are neighbors for occlusion traversal as well.
        _ADJ.setdefault(a, set()).add(b)
        _ADJ.setdefault(b, set()).add(a)

        _NORM_CACHE.clear()
        return True

    # -- occlusion ----------------------------------------------------------

    def blocked(self, a, b):
        """Return True if the segment a->b crosses a third probe sphere.

        Only neighbors of ``a`` in the maintained adjacency table are
        inspected; the endpoint spheres a and b are excluded.
        """
        if a not in _PROBES:
            raise KeyError(a)
        if b not in _PROBES:
            raise KeyError(b)
        if a == b:
            raise ValueError("blocked() requires two distinct probes")

        ax, ay, az, _ar = _PROBES[a]
        bx, by, bz, _br = _PROBES[b]

        for c in _ADJ.get(a, ()):
            if c == a or c == b:
                continue
            sphere = _PROBES.get(c)
            if sphere is None:
                continue
            cx, cy, cz, cr = sphere
            if _segment_sphere_hit(ax, ay, az, bx, by, bz,
                                   cx, cy, cz, cr):
                return True
        return False

    # -- weights ------------------------------------------------------------

    def weight(self, a, b):
        """Visible weight of edge a-b: 0.0 if occluded, else 1/distance."""
        if a not in _PROBES:
            raise KeyError(a)
        if b not in _PROBES:
            raise KeyError(b)
        if a == b:
            raise ValueError("weight() requires two distinct probes")

        if self.blocked(a, b):
            return 0.0

        ax, ay, az, _ = _PROBES[a]
        bx, by, bz, _ = _PROBES[b]
        dx = ax - bx
        dy = ay - by
        dz = az - bz
        d2 = dx * dx + dy * dy + dz * dz
        if d2 <= 0.0:
            raise ValueError("coincident probe centers have no finite distance")
        return 1.0 / math.sqrt(d2)

    def normalize(self, a):
        """Normalized weight sum over a's linked edges.

        Returns exactly 1.0 when at least one linked neighbor is visible
        (positive weight), and 0.0 when ``a`` is unknown or has no visible
        linked neighbor.  The result is memoized until the graph changes so
        that 100k repeated calls stay well inside the performance budget.
        """
        cached = _NORM_CACHE.get(a)
        if cached is not None:
            return cached

        if a not in _PROBES:
            _NORM_CACHE[a] = 0.0
            return 0.0

        total = 0.0
        for b in _LINKED.get(a, ()):
            total += self.weight(a, b)

        result = 1.0 if total > 0.0 else 0.0
        _NORM_CACHE[a] = result
        return result
