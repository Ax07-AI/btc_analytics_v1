# ZigZag

Canonical structural ZigZag for BTCUSDC.

- registry: `p7c.v1`
- ATR period: 14
- reversal threshold: `2.0 × ATR14`
- closed candles only
- confirmed swings only
- `pivot_time` is the geometric extreme
- `confirmed_at` is the first candle where the swing is causally observable

This package is intentionally independent from P5 chart-pattern pivots for now.
