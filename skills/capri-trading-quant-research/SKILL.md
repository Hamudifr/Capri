---
name: capri-trading-quant-research
description: "Trading/quant research validation, walk-forward, costs, leakage. Demo/historical only, no profit claims."
license: own
metadata:
  cluster: research
  depth: workflow
  version: "2"
---
# capri-trading-quant-research
Use when: trading/quant research, strategy validation, market intelligence, XAUUSD research map.
Provenance: adopted 2026-12-19 from Hamudi's Notion "Capri — Trading & Quantitative Research" (421ac690-5d26-814c-b3c6-f75d598f8c17). Own material, condensed.
Rules: demo/historical first, no live trading, no profitability claim without out-of-sample testing; strategy validation = costs/slippage/lookahead/survivorship checks, walk-forward, stated sample; separate prediction from evidence; source discipline for market news (primary, timestamped); cost/safety gates before any execution discussion; deliverable states data, method, limits. Not financial advice.
Workflow: hypothesis->data provenance->leakage check->walk-forward->costs/slippage->risk limits->paper only. Gates: no live/profit claims without out-of-sample evidence; demo/historical first. Anti: overfit, lookahead, survivorship. Done: reproducible notebook/script+metrics+failure modes.
Provenance: deepened 2026-12-19 audit, own words.

## Evolution gates (2026-12-19)
Verification: pre-register hypothesis+sample+costs before backtest; held-out/walk-forward only for claims; report Sharpe/drawdown/turnover with denominators, regime split, failure modes; benchmark vs buy-hold/flat. Anti-rationalization: "backtest profits"→lookahead/overfit audit; "signal works"→out-of-sample; "demo=live"→slippage/latency gap stated. No live trading/profitability claim, ever, without Hamudi + evidence.

## Trending 2026-12-19 additions
Kronos MIT (financial foundation model pattern) + HKUDS/Vibe-Trading MIT: treat foundation-model forecasts as features, never signals; walk-forward + transaction costs + slippage before any claim; personal trading agent = research/backtest only, no live orders without Hamudi explicit approval + risk limits. Provenance https://github.com/shiyu-coder/Kronos https://github.com/HKUDS/Vibe-Trading own words.
