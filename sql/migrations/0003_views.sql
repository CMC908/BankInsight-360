-- BankInsight 360 - migration 0003: subject views.
-- Exchange rates, inflation, credit, deposits and inclusion are views over the single observations
-- table, so each figure is stored once with one unit and one provenance record.
SET search_path TO bankinsight, public;

CREATE VIEW observation_details AS
SELECT o.observation_id, i.indicator_id, i.name AS indicator_name, i.category, o.unit_code, u.label AS unit_label,
       o.frequency, p.label AS period, p.period_start, p.period_end, o.value, i.source_id, s.name AS source_name,
       o.source_series, o.note, o.quality_flag, i.status AS indicator_status, o.loaded_at
FROM observations o
JOIN indicators i USING (indicator_id)
JOIN units u ON u.unit_code = o.unit_code
JOIN reporting_periods p USING (period_id)
JOIN data_sources s ON s.source_id = i.source_id;

CREATE VIEW exchange_rates AS
SELECT indicator_id, indicator_name, period, period_end, value, unit_code, source_name
FROM observation_details WHERE category = 'fx' AND quality_flag = 'ok';

CREATE VIEW inflation_statistics AS
SELECT indicator_id, indicator_name, period, period_end, value, unit_code, source_name
FROM observation_details WHERE category = 'prices' AND quality_flag = 'ok';

CREATE VIEW credit_statistics AS
SELECT indicator_id, indicator_name, period, period_end, value, unit_code, source_name
FROM observation_details
WHERE quality_flag = 'ok' AND indicator_id IN ('odc_private_credit', 'odc_government_claims', 'fsi_gross_loans',
      'fas_bank_loans', 'fas_bank_loans_gdp', 'wb_private_credit_gdp', 'private_credit_to_deposits', 'fsi_npl', 'npl_ratio');

CREATE VIEW deposit_statistics AS
SELECT indicator_id, indicator_name, period, period_end, value, unit_code, source_name
FROM observation_details
WHERE quality_flag = 'ok' AND indicator_id IN ('odc_transferable_deposits', 'odc_other_deposits', 'odc_deposits',
      'fsi_customer_deposits', 'fas_bank_deposits', 'fas_bank_deposits_gdp', 'fas_depositors_per_1000');

CREATE VIEW financial_inclusion_indicators AS
SELECT indicator_id, indicator_name, period, period_end, value, unit_code, source_name
FROM observation_details WHERE category IN ('inclusion', 'digital') AND quality_flag = 'ok';

CREATE VIEW latest_values AS
SELECT DISTINCT ON (indicator_id) indicator_id, indicator_name, category, period, period_end, value, unit_code, source_name
FROM observation_details WHERE quality_flag = 'ok'
ORDER BY indicator_id, period_end DESC;
