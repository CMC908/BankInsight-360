-- BankInsight 360 - example queries (schema bankinsight). Run with: psql -d bankinsight -f sql/example_queries.sql
SET search_path TO bankinsight, public;

-- 1. Latest value of every verified indicator
SELECT indicator_id, indicator_name, period, round(value::numeric, 2) AS value, unit_code
FROM latest_values ORDER BY category, indicator_id;

-- 2. Banking-sector NPL ratio and capital adequacy, last 8 quarters
SELECT p.label AS quarter,
       max(o.value) FILTER (WHERE o.indicator_id = 'npl_ratio')              AS npl_ratio_pct,
       max(o.value) FILTER (WHERE o.indicator_id = 'capital_adequacy_ratio') AS car_pct
FROM observations o JOIN reporting_periods p USING (period_id)
WHERE o.indicator_id IN ('npl_ratio', 'capital_adequacy_ratio') AND o.quality_flag = 'ok'
GROUP BY p.label, p.period_end ORDER BY p.period_end DESC LIMIT 8;

-- 3. Year-on-year growth of private-sector credit (matched by date, not by row position)
SELECT cur.period, round((cur.value / 1e9)::numeric, 2) AS credit_zmw_bn,
       round((100 * (cur.value / prev.value - 1))::numeric, 1) AS yoy_pct
FROM credit_statistics cur
JOIN credit_statistics prev
  ON prev.indicator_id = cur.indicator_id
 AND prev.period_end = (date_trunc('month', cur.period_end - interval '1 year') + interval '1 month - 1 day')::date
WHERE cur.indicator_id = 'odc_private_credit'
ORDER BY cur.period_end DESC LIMIT 12;

-- 4. Policy rate decisions
SELECT period AS decision_date, value AS policy_rate_pct FROM observation_details
WHERE indicator_id = 'boz_policy_rate' ORDER BY period_end;

-- 5. Bank comparison, FY2024, kwacha millions, with reporting basis
SELECT f.name, b.basis, b.entity,
       round((max(b.value) FILTER (WHERE b.field = 'total_assets') / 1000)::numeric, 0)      AS total_assets_zmw_mn,
       round((max(b.value) FILTER (WHERE b.field = 'customer_deposits') / 1000)::numeric, 0) AS deposits_zmw_mn,
       round((max(b.value) FILTER (WHERE b.field = 'profit_after_tax') / 1000)::numeric, 0)  AS profit_zmw_mn
FROM bank_financials b JOIN financial_institutions f USING (institution_id)
WHERE b.period_end = '2024-12-31' GROUP BY f.name, b.basis, b.entity ORDER BY total_assets_zmw_mn DESC NULLS LAST;

-- 6. Observations excluded by validation, with the reason
SELECT indicator_id, period, value, quality_flag FROM observation_details WHERE quality_flag <> 'ok';

-- 7. Data update history
SELECT update_id, started_at, finished_at, status, observations_loaded FROM data_updates ORDER BY update_id DESC;
