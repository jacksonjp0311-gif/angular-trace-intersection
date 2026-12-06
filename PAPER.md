# Angular Trace Intersection

**Mapping Weight-to-Outcome Correlation Through Bidirectional Residual-Stream Geometry**

James Paul Jackson  
2026-12-06  
Status: DRAFT — HOLD  
Evidence label: Open

Companion instruments: Aperture (capture), Pallium (forward angle).

---

## Abstract

We propose a method for locating the weight positions that are causally load-bearing for a given model outcome. A forward residual-stream angle trace records the turn taken at each layer. A backward angle trace records the turn demanded by the final token. Their intersection — positions where the actual turn and the demanded turn agree — forms a directed, weighted graph. Iterating across prompts accumulates a map from weight position to behavior. The method is offered as a candidate replacement for blind weight-space search. No experiment has been run. All claims are Open.

## 1. Motivation

The residual stream of a transformer is a preserved signal. Each layer adds a turn to that signal. Pallium measures the forward turn as the arccosine of the normalized dot product between a layer’s input and output activations. The first Pallium control showed that a pure row-permutation intervention can produce a final bearing that a restricted affine baseline cannot match, yet the next-token prediction remains unchanged. Geometric separation and functional consequence are separable.

This result raises a more precise question: which weight positions are responsible for the turns that actually reach the token, and which turns are spectators? Ablation-based methods (causal tracing) can identify important positions but do not record direction. Logit-lens and tuned-lens methods read backward from the output but do not intersect with a measured forward trajectory. The missing operation is the intersection of the two traces.

## 2. Definitions

**Forward angle** at layer ℓ for a given prompt:

\[
\theta_\ell^{\mathrm{fwd}} = \arccos\left(\frac{\langle h_\ell^{\mathrm{in}}, h_\ell^{\mathrm{out}}\rangle}{\|h_\ell^{\mathrm{in}}\| \|h_\ell^{\mathrm{out}}\|}\right)
\]

**Backward angle** at layer ℓ is the angle that would be required at that layer to produce the observed final residual, given the context that arrived from prior layers. It is obtained by walking the residual backward from the final token and testing candidate input directions against the preserved stream until the measured forward angle is reproduced. It is a search, not a closed-form inverse.

**Intersection node** at layer ℓ, position p:

\[
I_{\ell,p} = w\bigl(|\theta_\ell^{\mathrm{fwd}} - \theta_\ell^{\mathrm{bwd}}| < \epsilon\bigr)
\]

where w is a weight derived from the magnitude of the turn and the confidence of the backward match. Nodes with low weight are spectators for that outcome.

**Reference graph** is the accumulation of intersection nodes across a set of prompts labeled by outcome. High-weight nodes that recur for the same outcome become candidate routing entries.

## 3. Protocol

1. Capture the residual stream for a prompt using Aperture (byte-identical l_out tensors via llama.cpp cb_eval).
2. Compute the forward angle trace with Pallium.
3. Compute the backward angle trace by residual walk from the final token, using the preserved residual as the rejection criterion for candidate inputs.
4. Intersect the two traces. Record weighted nodes.
5. Repeat across a pre-registered prompt set with known outcomes.
6. Aggregate. Report density, stability across models, and rank correlation with edit success on a held-out set.

**Primary success criterion (Open)**  
The intersection graph is sparse, stable across at least two open-weight models, and positions ranked in the top decile by the method predict successful targeted edits better than random position selection or standard ablation baselines, as measured by next-token change on a held-out set, scored by two independent scorers.

**Falsification**  
The graph is dense at every layer, or high-ranked positions do not outperform baselines.

## 4. Relation to existing methods

Causal tracing (Meng et al.) restores individual positions after corruption and measures recovery. It yields a binary importance map without direction. Activation patching tests single positions. Steering vectors move activations without editing weights. The present method differs by requiring agreement between a measured forward trajectory and a backward demand, producing a directed edge rather than a binary hit. The pieces exist in the literature. The closed loop does not.

## 5. Constraints and non-claims

- The backward trace is a bounded search, not a unique inverse. Nonlinearity and attention mixing produce sets of valid paths; context shrinks the set but does not guarantee uniqueness.
- No claim is made that intersections will be sparse.
- No claim is made that the resulting map will transfer across model families.
- No claim is made that targeted edits based on the map will succeed.
- Parameter budget, model weights, and evaluation protocol must be pre-registered before any run.

## 6. HOLD Gate

> Method only. Forward and backward traces have not been intersected. No graph has been built. No edit has been attempted. All quantitative statements are Open.

## References

- Aperture. Local residual-stream capture for GGUF models. https://github.com/jacksonjp0311-gif/aperture
- Pallium. Angular displacement measurement. https://github.com/jacksonjp0311-gif/pallium
- Meng et al. Locating and Editing Factual Associations in GPT. 2022.
- Geva et al. Transformer Feed-Forward Layers Are Key-Value Memories. 2021.

---

*Initialized 2026-12-06. Companion to Aperture and Pallium. Additive to the organogenesis and RCTT record.*
