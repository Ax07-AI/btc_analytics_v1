# Pattern Calibration

P8A is a diagnostic layer for chart-pattern detection.

It applies the **unchanged P5.v2 rules** to two causal structural inputs:

- `p5_pivots` — canonical P5 local extrema;
- `zigzag_p7c` — confirmed ZigZag swings from `p7c.v1`.

The module stores accepted and rejected candidate windows, their normalized metrics,
rejection reasons, and whether a P5 candidate survived production duplicate suppression.

It does **not** replace the P5 registry, create trading signals, or use forward outcomes to
accept/reject a pattern.
