# Pre-registered Protocol — First Capture

**Angular Trace Intersection**  
Version: 0.2  
Status: FROZEN for first run  
Evidence label: Open (protocol only; not yet executed)

This document freezes the constraints for the first intersection capture. It is written before any data are collected. Deviations require a new version and a new prereg.

Version 0.2 adds an independent angle-sensitivity ranking. Both rankings are computed from the same residuals. Agreement between them is reported. Disagreement is data. Thresholds for the intersection path are unchanged.

## 1. Scope

- One model only (the same open-weight GGUF model used for the R1201 Pallium control).
- One prompt class only (the same narrow class used for the R1201 control).
- No expansion to additional behaviors or models in this run.

## 2. Forward trace (Pallium)

- Capture residual streams via Aperture.
- Compute forward angle \(\theta_\ell^{\mathrm{fwd}}\) at each layer as defined in PAPER.md.
- Pre-filter: discard any prompt whose forward bearings are unstable (variance above a threshold fixed in the capture script before run). Only stable forward traces enter the intersection.

## 3. Backward trace — tightened constraints

The backward step remains a search. The following constraints are applied to reduce the search space before any intersection is recorded:

- **Context window**: restrict the backward walk to a narrow window of ±8 tokens around the target token. Do not walk the full residual history.
- **Match-confidence floor**: a candidate input direction is accepted only if its reconstructed angle matches the measured forward angle within a pre-set tolerance (fixed in script; recommended starting value 0.05 rad).
- **Rejection threshold**: candidates below the match-confidence floor are discarded. No soft inclusion.
- **Directional agreement**: require agreement in both angle and magnitude (not angle alone). Magnitude is the Euclidean norm of the residual update.
- **No post-hoc relaxation**: thresholds are fixed before capture. If zero intersections survive, the run reports that result. Thresholds are not lowered after seeing the data.

## 4. Angle-sensitivity ranking (independent)

Computed from the same residuals. No backward search required.

- At each layer, compute the finite-difference sensitivity of the forward angle to a small perturbation of the residual update direction.
- Rank layers by sensitivity magnitude.
- Discard the bottom quartile.
- This ranking does not depend on the quality of the backward approximation.

## 5. Intersection and ranking

- An intersection node is recorded only when both forward and backward traces agree under the constraints above.
- Rank surviving nodes by joint confidence:  
  \(\text{joint} = (\text{forward stability}) \times (\text{backward match confidence}) \times (\text{recurrence across the prompt set})\).
- Discard the bottom quartile of the ranked list before any edit test.
- Report density (nodes per layer) and recurrence against the baseline (same prompts, no intervention).

## 6. Agreement report

- Report the set of (prompt, layer) pairs that appear in both the top intersection ranking and the top sensitivity ranking.
- Agreement is a stronger candidate set for the first edit test.
- Disagreement is reported as data about where the backward approximation is weak. It does not invalidate either ranking.

## 7. Edit test (held-out)

- On a held-out subset of the same prompt class, edit only the top-ranked surviving nodes (preferring agreement nodes when available).
- Compare next-token change against:
  - ablation of the same positions, and
  - random position selection of equal count.
- Primary metric: whether top-ranked intersections predict token change better than both controls, scored by two independent scorers.
- No claim is made if the comparison is null or reversed.

## 8. What is reported regardless of outcome

- Density of intersections after rejection.
- Recurrence rate of surviving nodes across the prompt set.
- Rank correlation (or lack thereof) with edit success.
- Agreement count between the two rankings.
- Explicit statement of whether the graph was sparse-and-stable or dense-and-uninformative.

## 9. HOLD

This protocol does not lift the HOLD. The HOLD lifts only if the primary success criterion in PAPER.md is met on the data collected under this protocol. Until then, all quantitative statements remain Open.

---

*Version 0.1 frozen 2026-12-07. Version 0.2 (sensitivity ranking) frozen 2026-12-07. Companion to PAPER.md. Additive to Aperture and Pallium.*
