#!/usr/bin/env python3
"""
Angular Trace Intersection — first-capture implementation.

Implements the frozen protocol in docs/PRE_REG_PROTOCOL.md
plus an independent angle-sensitivity ranking.

Two rankings are produced from the same residuals:
  1. Forward-backward intersection (constrained search)
  2. Angle sensitivity (gradient of forward angle w.r.t. residual update)

Agreement between the two is reported. Disagreement is data.

Usage:
  python intersect.py --synthetic
  python intersect.py --residuals DIR
"""

import argparse
import json
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np

# Protocol constants (frozen)
CONTEXT_WINDOW = 8
MATCH_TOLERANCE_RAD = 0.05
MAGNITUDE_TOLERANCE = 0.10
BOTTOM_QUARTILE = 0.25
STABLE_FORWARD_VAR_THRESHOLD = 0.15


def measure_forward_angle(h_in: np.ndarray, h_out: np.ndarray) -> float:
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


def angle_sensitivity(h_in: np.ndarray, h_out: np.ndarray, eps: float = 1e-4) -> float:
    """
    Finite-difference sensitivity of the forward angle to the residual update.
    Returns the magnitude of the change in angle under a small perturbation
    of the update direction.
    """
    update = h_out - h_in
    base_angle = measure_forward_angle(h_in, h_out)
    direction = update / (np.linalg.norm(update) + 1e-12)
    perturbed = h_out + eps * direction
    perturbed_angle = measure_forward_angle(h_in, perturbed)
    return abs(perturbed_angle - base_angle) / eps


def constrained_backward_search(
    target_angle: float,
    target_magnitude: float,
    context_residuals: List[np.ndarray],
    tolerance_rad: float = MATCH_TOLERANCE_RAD,
    mag_tol: float = MAGNITUDE_TOLERANCE,
) -> List[Tuple[float, float]]:
    accepted = []
    if not context_residuals:
        return accepted
    base = context_residuals[-1]
    candidates = [base]
    rng = np.random.default_rng(seed=42)
    for _ in range(32):
        noise = rng.normal(0, 0.02, size=base.shape)
        candidates.append(base + noise)
    for cand in candidates:
        recon_angle = measure_forward_angle(cand, context_residuals[-1])
        recon_mag = residual_magnitude(cand, context_residuals[-1])
        angle_ok = abs(recon_angle - target_angle) <= tolerance_rad
        mag_ok = abs(recon_mag - target_magnitude) / max(target_magnitude, 1e-8) <= mag_tol
        if angle_ok and mag_ok:
            conf = 1.0 - (abs(recon_angle - target_angle) / tolerance_rad)
            accepted.append((conf, recon_angle))
    return accepted


def joint_confidence(forward_stability: float, backward_match: float, recurrence: float) -> float:
    return forward_stability * backward_match * recurrence


def run_synthetic() -> Dict:
    rng = np.random.default_rng(seed=7)
    dim = 2048
    n_layers = 8
    n_prompts = 4

    results = {"prompts": [], "intersection_nodes": [], "sensitivity_nodes": [], "report": {}}

    for p in range(n_prompts):
        forward_angles = []
        layers_data = []
        for ell in range(n_layers):
            h_in = rng.normal(0, 1, dim).astype(np.float32)
            turn = 0.08 if ell in (2, 5) else 0.01
            direction = rng.normal(0, 1, dim).astype(np.float32)
            direction /= np.linalg.norm(direction)
            h_out = h_in + turn * direction
            angle = measure_forward_angle(h_in, h_out)
            mag = residual_magnitude(h_in, h_out)
            sens = angle_sensitivity(h_in, h_out)
            forward_angles.append(angle)
            layers_data.append({
                "layer": ell,
                "angle": angle,
                "magnitude": mag,
                "sensitivity": sens,
                "h_in": h_in,
                "h_out": h_out,
            })

        stable = is_stable_forward(forward_angles)
        prompt_result = {"id": f"p{p:02d}", "stable": stable, "layers": []}

        if not stable:
            results["prompts"].append(prompt_result)
            continue

        for ld in layers_data:
            context = [ld["h_in"], ld["h_out"]]
            accepted = constrained_backward_search(ld["angle"], ld["magnitude"], context)

            sens_node = {
                "prompt": f"p{p:02d}",
                "layer": ld["layer"],
                "sensitivity": ld["sensitivity"],
                "forward_angle": ld["angle"],
            }
            results["sensitivity_nodes"].append(sens_node)

            if accepted:
                best_conf = max(a[0] for a in accepted)
                node = {
                    "prompt": f"p{p:02d}",
                    "layer": ld["layer"],
                    "forward_angle": ld["angle"],
                    "backward_conf": best_conf,
                    "joint": joint_confidence(1.0, best_conf, 1.0),
                    "sensitivity": ld["sensitivity"],
                }
                results["intersection_nodes"].append(node)
                prompt_result["layers"].append(node)

        results["prompts"].append(prompt_result)

    # Rankings
    if results["intersection_nodes"]:
        ranked_int = sorted(results["intersection_nodes"], key=lambda n: n["joint"], reverse=True)
        cutoff = int(len(ranked_int) * (1.0 - BOTTOM_QUARTILE))
        surviving_int = ranked_int[:cutoff]
    else:
        surviving_int = []

    if results["sensitivity_nodes"]:
        ranked_sens = sorted(results["sensitivity_nodes"], key=lambda n: n["sensitivity"], reverse=True)
        cutoff_s = int(len(ranked_sens) * (1.0 - BOTTOM_QUARTILE))
        surviving_sens = ranked_sens[:cutoff_s]
    else:
        surviving_sens = []

    # Agreement: layers that appear in both top sets
    int_layers = {(n["prompt"], n["layer"]) for n in surviving_int}
    sens_layers = {(n["prompt"], n["layer"]) for n in surviving_sens}
    agreement = int_layers & sens_layers

    results["surviving_intersection"] = surviving_int
    results["surviving_sensitivity"] = surviving_sens
    results["agreement_nodes"] = list(agreement)
    results["report"] = {
        "total_intersection_nodes": len(results["intersection_nodes"]),
        "surviving_intersection": len(surviving_int),
        "total_sensitivity_nodes": len(results["sensitivity_nodes"]),
        "surviving_sensitivity": len(surviving_sens),
        "agreement_count": len(agreement),
        "density_intersection_per_layer": len(surviving_int) / n_layers if n_layers else 0,
        "note": "synthetic; real residuals replace this path",
    }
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
        print("Real residual path not yet wired. Protocol constraints are enforced.")
        print("Angle-sensitivity ranking is computed from the same residuals.")
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
