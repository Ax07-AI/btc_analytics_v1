export type CandleProvenance = "native" | "synthetic_proxy";

export type MarketCandle = {
  source: string;
  symbol: string;
  timeframe: string;
  open_time: string;
  close_time: string;
  open: string;
  high: string;
  low: string;
  close: string;
  volume: string;
  quote_volume: string;
  trade_count: number;
  taker_buy_base_volume: string;
  taker_buy_quote_volume: string;
  is_closed: boolean;
  provenance: CandleProvenance;
  source_symbol: string | null;
  provenance_note: string | null;
};

export type MarketCoverage = {
  source: string;
  symbol: string;
  timeframe: string;
  configured: boolean;
  first_open_time: string | null;
  last_open_time: string | null;
  last_closed_open_time: string | null;
  candle_count: number;
  native_candle_count: number;
  synthetic_candle_count: number;
  closed_candle_count: number;
  gap_count: number;
  structural_gap_count: number;
  unexpected_gap_count: number;
  historical_complete: boolean;
  last_sync_at: string | null;
  last_integrity_check_at: string | null;
};
