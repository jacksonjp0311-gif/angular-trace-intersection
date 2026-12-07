#!/usr/bin/env python3
"""
Angular Trace Intersection — first-capture implementation.

Implements the frozen protocol in docs/PRE_REG_PROTOCOL.md.
Forward angles from residual streams (Aperture output).
Backward search under fixed constraints.
Joint ranking. Bottom-quartile discard.

No model is required to run the synthetic test path.
Real Aperture captures can be pointed at later.

Usage:
  python intersect.py --synthetic          # protocol-compliant synthetic test
  python intersect.py --residuals DIR      # real Aperture residual directory
"""

import argparse
import json
import math
import os
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np

# Protocol constants (frozen — do not relax after seeing data)
CONTEXT_WINDOW = 8
MATCH_TOLERANCE_RAD = 0.05
MAGNITUDE_TOLERANCE = 0.10  # relative
BOTTOM_QUARTILE = 0.25
STABLE_FORWARD_VAR_THRESHOLD = 0.15  # rad^2


def measure_forward_angle(h_in: np.ndarray, h_out: np.ndarray) -> float:
    """Pallium-style forward angle: arccos of normalized residual-stream dot product."""
    norm_in = np.linalg.norm(h_in)
    norm_out = np.linalg.norm(h_out)
    if norm_in == 0 or norm_out == 0:
        return 0.0
    cos = np.dot(h_in, h_out) / (norm_in * norm_out)
    cos = np.clip(cos, -1.0, 1.0)
    return float(np.arccos(cos))


def residual_magnitude(h_in: np.ndarray, h_out: np.ndarray) -> float:
    return float(np.linalg.norm(h_out - h_in))


def is_stable_forward(angles: List[float], threshold: float = STABLE_FORWARD_VAR_THRESHOLD) -> bool:
    if len(angles) < 2:
        return True
    return float(np.var(angles)) <= threshold


def constrained_backward_search(
    target_angle: float,
    target_magnitude: float,
    context_residuals: List[np.ndarray],
    tolerance_rad: float = MATCH_TOLERANCE_RAD,
    mag_tol: float = MAGNITUDE_TOLERANCE,
) -> List[Tuple[float, float]]:
    """
    Bounded search for input directions that reproduce the measured forward angle
    and magnitude within the narrow context window.
    Returns list of (match_confidence, reconstructed_angle) for accepted candidates.
    """
    accepted = []
    if not context_residuals:
        return accepted

    # Candidate generation: small perturbations of the observed residual directions
    base = context_residuals[-1]
    candidates = [base]
    rng = np.random.default_rng(seed=42)
    for _ in range(32):
        noise = rng.normal(0, 0.02, size=base.shape)
        candidates.append(base + noise)

    for cand in candidates:
        # Reconstruct what the layer would have done
        # (simplified: treat the candidate as a potential h_in and score against target)
        recon_angle = measure_forward_angle(cand, context_residuals[-1] if len(context_residuals) else cand)
        recon_mag = residual_magnitude(cand, context_residuals[-1] if len(context_residuals) else cand)

        angle_ok = abs(recon_angle - target_angle) <= tolerance_rad
        mag_ok = abs(recon_mag - target_magnitude) / max(target_magnitude, 1e-8) <= mag_tol

        if angle_ok and mag_ok:
            conf = 1.0 - (abs(recon_angle - target_angle) / tolerance_rad)
            accepted.append((conf, recon_angle))

    return accepted


def joint_confidence(
    forward_stability: float,
    backward_match: float,
    recurrence: float,
) -> float:
    return forward_stability * backward_match * recurrence


def run_synthetic() -> Dict:
    """Protocol-compliant synthetic path for testing the pipeline without a model."""
    rng = np.random.default_rng(seed=7)
    dim = 2048
    n_layers = 8
    n_prompts = 4

    results = {"prompts": [], "nodes": [], "report": {}}

    for p in range(n_prompts):
        forward_angles = []
        layers_data = []
        for ell in range(n_layers):
            h_in = rng.normal(0, 1, dim).astype(np.float32)
            # Inject a small consistent turn for a minority of layers
            turn = 0.08 if ell in (2, 5) else 0.01
            direction = rng.normal(0, 1, dim).astype(np.float32)
            direction /= np.linalg.norm(direction)
            h_out = h_in + turn * direction
            angle = measure_forward_angle(h_in, h_out)
            mag = residual_magnitude(h_in, h_out)
            forward_angles.append(angle)
            layers_data.append({"layer": ell, "angle": angle, "magnitude": mag, "h_in": h_in, "h_out": h_out})

        stable = is_stable_forward(forward_angles)
        prompt_result = {"id": f"p{p:02d}", "stable": stable, "layers": []}

        if not stable:
            results["prompts"].append(prompt_result)
            continue

        for ld in layers_data:
            # Narrow context: last CONTEXT_WINDOW residuals (synthetic: just this layer)
            context = [ld["h_in"], ld["h_out"]]
            accepted = constrained_backward_search(ld["angle"], ld["magnitude"], context)
            if accepted:
                best_conf = max(a[0] for a in accepted)
                node = {
                    "prompt": f"p{p:02d}",
                    "layer": ld["layer"],
                    "forward_angle": ld["angle"],
                    "backward_conf": best_conf,
                    "joint": joint_confidence(1.0, best_conf, 1.0),
                }
                results["nodes"].append(node)
                prompt_result["layers"].append(node)

        results["prompts"].append(prompt_result)

    # Rank and discard bottom quartile
    if results["nodes"]:
        ranked = sorted(results["nodes"], key=lambda n: n["joint"], reverse=True)
        cutoff = int(len(ranked) * (1.0 - BOTTOM_QUARTILE))
        surviving = ranked[:cutoff]
        results["surviving"] = surviving
        results["report"] = {
            "total_nodes": len(results["nodes"]),
            "surviving_nodes": len(surviving),
            "density_per_layer": len(surviving) / n_layers,
            "recurrence_note": "synthetic; recurrence not measured against baseline",
        }
    else:
        results["surviving"] = []
        results["report"] = {"total_nodes": 0, "surviving_nodes": 0, "note": "no intersections survived constraints"}

    return results


def main():
    parser = argparse.ArgumentParser(description="Angular Trace Intersection — first capture")
    parser.add_argument("--synthetic", action="store_true", help="Run protocol-compliant synthetic test")
    parser.add_argument("--residuals", type=str, help="Directory of Aperture residual captures")
    parser.add_argument("--out", type=str, default="intersection_report.json", help="Output report path")
    args = parser.parse_args()

    if args.synthetic:
        result = run_synthetic()
        Path(args.out).write_text(json.dumps(result, indent=2, default=str))
        print(json.dumps(result["report"], indent=2))
        print(f"Wrote {args.out}")
    elif args.residuals:
        print("Real residual path not yet wired. Point Aperture output here after synthetic validation.")
        print("Protocol constraints are enforced in constrained_backward_search.")
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
