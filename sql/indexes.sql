-- BankInsight 360 - migration 0002: indexes for the dashboard and report queries.
SET search_path TO bankinsight, public;

CREATE INDEX idx_obs_indicator_period ON observations (indicator_id, period_id);
CREATE INDEX idx_obs_period ON observations (period_id);
CREATE INDEX idx_obs_quality ON observations (quality_flag) WHERE quality_flag <> 'ok';
CREATE INDEX idx_periods_end ON reporting_periods (frequency, period_end);
CREATE INDEX idx_indicators_category ON indicators (category);
CREATE INDEX idx_bank_fin_institution ON bank_financials (institution_id, period_end);
