"""Tests for geometry_span_generate — node coordinate math for straight and curved spans.

These tests verify the alignment formulas without importing the MCP server
(which requires a live MIDAS connection). The math functions mirror the
implementation in server._geometry_span_generate().
"""

import math
import pytest


# ---------------------------------------------------------------------------
# Mirror the geometry logic from server.py so we can test it independently
# ---------------------------------------------------------------------------

def compute_nodes(span_length, max_spacing, girder_offsets, alignment):
    """Pure-Python replica of the geometry computation in _geometry_span_generate."""
    n_elem = math.ceil(span_length / max_spacing)
    actual_spacing = span_length / n_elem
    arc_positions = [i * actual_spacing for i in range(n_elem + 1)]

    align_type = alignment.get("type", "straight")
    x0 = alignment.get("start_x", 0.0)
    y0 = alignment.get("start_y", 0.0)
    z0 = alignment.get("start_z", 0.0)
    beta = math.radians(alignment.get("start_bearing", 0.0))

    def point_at(s, d):
        if align_type == "straight":
            cx = x0 + s * math.cos(beta)
            cy = y0 + s * math.sin(beta)
            return (round(cx - d * math.sin(beta), 6),
                    round(cy + d * math.cos(beta), 6), z0)
        else:
            R = alignment["radius"]
            direction = alignment.get("direction", "left")
            alpha = s / R
            if direction == "left":
                bearing_at_s = beta + alpha
                eff_R = R - d
                px = x0 - R * math.sin(beta) + eff_R * math.sin(bearing_at_s)
                py = y0 + R * math.cos(beta) - eff_R * math.cos(bearing_at_s)
            else:
                bearing_at_s = beta - alpha
                eff_R = R + d
                px = x0 + R * math.sin(beta) - eff_R * math.sin(bearing_at_s)
                py = y0 - R * math.cos(beta) + eff_R * math.cos(bearing_at_s)
            return (round(px, 6), round(py, 6), z0)

    result = []
    for d in girder_offsets:
        girder = []
        for s in arc_positions:
            girder.append(point_at(s, d))
        result.append(girder)
    return result, arc_positions


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

@pytest.mark.engineering
class TestStraightSpan:
    def test_node_count(self):
        """20 m span @ 2 m → 11 positions per girder."""
        nodes, positions = compute_nodes(20.0, 2.0, [0.0], {"type": "straight"})
        assert len(positions) == 11
        assert len(nodes[0]) == 11

    def test_start_at_origin(self):
        """First node of centerline girder is at start position."""
        nodes, _ = compute_nodes(10.0, 5.0, [0.0], {"type": "straight", "start_x": 5, "start_y": 3})
        x, y, z = nodes[0][0]
        assert abs(x - 5) < 1e-9
        assert abs(y - 3) < 1e-9

    def test_end_at_span_length(self):
        """Last node of centerline girder is at x0+span_length for bearing=0."""
        L = 20.0
        nodes, _ = compute_nodes(L, 2.0, [0.0], {"type": "straight"})
        x_end, y_end, _ = nodes[0][-1]
        assert abs(x_end - L) < 1e-9
        assert abs(y_end) < 1e-9

    def test_equal_spacing(self):
        """All segment lengths are equal."""
        nodes, positions = compute_nodes(15.0, 2.0, [0.0], {"type": "straight"})
        pts = nodes[0]
        spacings = [math.dist(pts[i], pts[i+1]) for i in range(len(pts)-1)]
        assert all(abs(s - spacings[0]) < 1e-9 for s in spacings)

    def test_girder_offset_perpendicular(self):
        """Girder at offset d is exactly d metres perpendicular to alignment."""
        nodes, _ = compute_nodes(10.0, 10.0, [-8.0, 0.0, 8.0],
                                 {"type": "straight", "start_bearing": 0})
        # At s=0, bearing=0, left direction is +Y
        x_left, y_left, _ = nodes[0][0]   # d=-8 (right → offset in -Y)
        x_center, y_center, _ = nodes[1][0]
        x_right, y_right, _ = nodes[2][0]  # d=+8 (left → offset in +Y)

        assert abs(x_left - 0) < 1e-9
        assert abs(y_left - (-8)) < 1e-9   # negative offset = right of travel
        assert abs(y_center) < 1e-9
        assert abs(y_right - 8) < 1e-9     # positive offset = left of travel

    def test_bearing_90deg(self):
        """With bearing=90°, span runs along +Y axis."""
        nodes, _ = compute_nodes(10.0, 10.0, [0.0],
                                 {"type": "straight", "start_bearing": 90})
        x_end, y_end, _ = nodes[0][-1]
        assert abs(x_end) < 1e-5
        assert abs(y_end - 10.0) < 1e-5

    def test_ceil_element_count(self):
        """23 m span @ 2 m → ceil(23/2)=12 elements → 13 nodes."""
        nodes, positions = compute_nodes(23.0, 2.0, [0.0], {"type": "straight"})
        assert len(positions) == 13

    def test_three_girders_total_nodes(self):
        """20 m, 2 m spacing, 3 girders → 11 × 3 = 33 nodes."""
        nodes, positions = compute_nodes(20.0, 2.0, [-8, 0, 8], {"type": "straight"})
        total = sum(len(g) for g in nodes)
        assert total == 33


@pytest.mark.engineering
class TestLeftCurve:
    """Left horizontal curve: center of curve to the left of travel direction."""

    R = 800.0  # m

    def test_start_at_origin(self):
        nodes, _ = compute_nodes(20.0, 20.0, [0.0],
                                 {"type": "curve", "radius": self.R, "direction": "left"})
        x, y, _ = nodes[0][0]
        assert abs(x) < 1e-9
        assert abs(y) < 1e-9

    def test_end_position_matches_formula(self):
        """End node X, Y match R·sin(L/R) and R·(1-cos(L/R)) for centerline."""
        L = 20.0
        nodes, _ = compute_nodes(L, 20.0, [0.0],
                                 {"type": "curve", "radius": self.R, "direction": "left"})
        x_end, y_end, _ = nodes[0][-1]
        expected_x = self.R * math.sin(L / self.R)
        expected_y = self.R * (1 - math.cos(L / self.R))
        assert abs(x_end - expected_x) < 1e-4
        assert abs(y_end - expected_y) < 1e-4

    def test_inner_girder_larger_y(self):
        """Left curve: inner girder (d=+8, left side) is at larger Y than outer.

        Positive offset = left of travel = toward curve center (+Y for left curve).
        At the span end all girders have moved in +Y; inner stays most positive.
        """
        L = 20.0
        nodes, _ = compute_nodes(L, 20.0, [-8, 0, 8],
                                 {"type": "curve", "radius": self.R, "direction": "left"})
        y_outer  = nodes[0][-1][1]   # d = -8 (right/outer)
        y_center = nodes[1][-1][1]   # d =  0
        y_inner  = nodes[2][-1][1]   # d = +8 (left/inner)
        assert y_outer < y_center < y_inner, (
            f"Expected outer < center < inner Y, got {y_outer:.4f} < {y_center:.4f} < {y_inner:.4f}"
        )

    def test_inner_girder_end_coordinates(self):
        """Inner girder (d=+8) end node matches formula: x=(R-d)sin(α), y=R-(R-d)cos(α)."""
        L = 20.0
        d = 8.0
        nodes_inner, _ = compute_nodes(L, 20.0, [d],
                                       {"type": "curve", "radius": self.R, "direction": "left"})
        alpha = L / self.R          # deflection angle (same for all girders)
        eff_R = self.R - d          # effective radius = 792
        exp_x = eff_R * math.sin(alpha)
        exp_y = self.R - eff_R * math.cos(alpha)   # includes the +d starting offset
        x_inner, y_inner, _ = nodes_inner[0][-1]
        assert abs(x_inner - exp_x) < 1e-4, f"X: {x_inner:.6f} vs expected {exp_x:.6f}"
        assert abs(y_inner - exp_y) < 1e-4, f"Y: {y_inner:.6f} vs expected {exp_y:.6f}"

    def test_all_nodes_in_xy_plane(self):
        """Z coordinate is constant (flat bridge)."""
        nodes, _ = compute_nodes(20.0, 2.0, [-8, 0, 8],
                                 {"type": "curve", "radius": self.R, "direction": "left",
                                  "start_z": 5.0})
        for girder in nodes:
            for (x, y, z) in girder:
                assert abs(z - 5.0) < 1e-9


@pytest.mark.engineering
class TestRightCurve:
    R = 800.0

    def test_start_at_origin(self):
        nodes, _ = compute_nodes(20.0, 20.0, [0.0],
                                 {"type": "curve", "radius": self.R, "direction": "right"})
        x, y, _ = nodes[0][0]
        assert abs(x) < 1e-9
        assert abs(y) < 1e-9

    def test_end_y_negative(self):
        """Right curve deflects bridge to the right → Y goes negative."""
        L = 20.0
        nodes, _ = compute_nodes(L, 20.0, [0.0],
                                 {"type": "curve", "radius": self.R, "direction": "right"})
        _, y_end, _ = nodes[0][-1]
        assert y_end < 0, f"Right curve should have Y < 0, got {y_end}"

    def test_symmetry_with_left_curve(self):
        """Right curve is Y-mirror of left curve for centerline."""
        L = 20.0
        nodes_L, _ = compute_nodes(L, 20.0, [0.0],
                                   {"type": "curve", "radius": self.R, "direction": "left"})
        nodes_R, _ = compute_nodes(L, 20.0, [0.0],
                                   {"type": "curve", "radius": self.R, "direction": "right"})
        for (x_l, y_l, _), (x_r, y_r, _) in zip(nodes_L[0], nodes_R[0]):
            assert abs(x_l - x_r) < 1e-4, f"X mismatch: {x_l} vs {x_r}"
            assert abs(y_l + y_r) < 1e-4, f"Y not mirrored: {y_l} vs {y_r}"
