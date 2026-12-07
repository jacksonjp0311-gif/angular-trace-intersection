![Angular Trace Intersection](banner.svg)

# Angular Trace Intersection

**Mapping weight-to-outcome correlation by intersecting forward and backward residual-stream angle traces.**

Status: DRAFT — HOLD  
Evidence label: Open (method proposed; not yet executed).

Companion instruments: [Aperture](https://github.com/jacksonjp0311-gif/aperture) (capture) and [Pallium](https://github.com/jacksonjp0311-gif/pallium) (forward angle measurement).

## Reading order

1. [PAPER.md](PAPER.md) — the method, definitions, protocol, and HOLD gate.
2. [docs/PRE_REG_PROTOCOL.md](docs/PRE_REG_PROTOCOL.md) — frozen constraints for the first capture.
3. [intersect.py](intersect.py) — implementation of the frozen protocol.
4. This README.

## First capture

```sh
python intersect.py --synthetic
```

Runs the protocol against synthetic residuals that obey the constraints (narrow window, match-confidence floor, angle + magnitude agreement, joint ranking, bottom-quartile discard). No model required. Real Aperture output can be pointed at later with `--residuals DIR`.

## Core claim (Open)

The positions where a forward residual-stream angle trace and a backward angle trace agree are the load-bearing weight positions for that outcome. Iterating across prompts builds a directed map from weight position to behavior. That map can then be used for targeted editing rather than blind search.

Falsified if the intersection graph is dense and uninformative, or if positions ranked high by the method do not predict edit success better than random or ablation baselines.

## What is not claimed

- No demonstration.
- No working inverse instrument.
- No claim that the intersections are sparse or stable.
- No consciousness or non-computational mechanism.

## HOLD Gate

> Method only. Forward and backward traces not yet intersected on real model residuals. All quantitative statements are Open.  
> First-capture constraints are frozen in [docs/PRE_REG_PROTOCOL.md](docs/PRE_REG_PROTOCOL.md).  
> Implementation is in [intersect.py](intersect.py).

---

*Initialized 2026-12-06. Protocol frozen 2026-12-07. Implementation added 2026-12-07. Companion to Aperture and Pallium.*
