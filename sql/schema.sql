-- BankInsight 360 - migration 0001: core schema.
-- Units and frequencies are enforced by composite foreign keys, so an observation can only be stored
-- in its indicator's unit and frequency (prevents accidental mixing of ZMW, ZMW millions, percent, ...).

CREATE SCHEMA IF NOT EXISTS bankinsight;
SET search_path TO bankinsight, public;

CREATE TABLE units (
    unit_code   text PRIMARY KEY,
    label       text NOT NULL,
    kind        text NOT NULL CHECK (kind IN ('currency', 'percent', 'index', 'count', 'rate', 'fx')),
    scale       numeric NOT NULL CHECK (scale > 0),
    currency    text
);

CREATE TABLE data_sources (
    source_id     text PRIMARY KEY,
    name          text NOT NULL,
    publisher     text,
    url           text NOT NULL,
    landing_page  text,
    access_method text,
    licence       text NOT NULL,
    frequency     text,
    methodology   text,
    reliability   text
);

CREATE TABLE indicators (
    indicator_id text PRIMARY KEY,
    name         text NOT NULL,
    category     text NOT NULL CHECK (category IN ('banking_sector', 'credit_deposits', 'rates', 'fx', 'prices',
                                                   'macro', 'inclusion', 'digital')),
    unit_code    text NOT NULL REFERENCES units (unit_code),
    frequency    char(1) NOT NULL CHECK (frequency IN ('A', 'Q', 'M', 'D', 'E')),
    source_id    text NOT NULL REFERENCES data_sources (source_id),
    status       text NOT NULL CHECK (status IN ('verified', 'limited', 'excluded')),
    is_derived   boolean NOT NULL DEFAULT false,
    description  text,
    formula      text,
    limitation   text,
    UNIQUE (indicator_id, unit_code),
    UNIQUE (indicator_id, frequency)
);

CREATE TABLE reporting_periods (
    period_id    serial PRIMARY KEY,
    frequency    char(1) NOT NULL CHECK (frequency IN ('A', 'Q', 'M', 'D', 'E')),
    label        text NOT NULL,
    period_start date NOT NULL,
    period_end   date NOT NULL,
    CHECK (period_end >= period_start),
    UNIQUE (frequency, label),
    UNIQUE (period_id, frequency)
);

CREATE TABLE financial_institutions (
    institution_id   text PRIMARY KEY,
    name             text NOT NULL,
    institution_type text NOT NULL DEFAULT 'commercial bank',
    website          text
);

CREATE TABLE data_updates (
    update_id           serial PRIMARY KEY,
    started_at          timestamptz NOT NULL DEFAULT now(),
    finished_at         timestamptz,
    status              text NOT NULL DEFAULT 'running' CHECK (status IN ('running', 'succeeded', 'failed')),
    observations_loaded integer,
    details             jsonb
);

CREATE TABLE observations (
    observation_id bigserial PRIMARY KEY,
    indicator_id   text NOT NULL,
    unit_code      text NOT NULL,
    frequency      char(1) NOT NULL,
    period_id      integer NOT NULL,
    value          double precision NOT NULL CHECK (value = value AND value <> 'Infinity' AND value <> '-Infinity'),
    source_series  text,
    note           text,
    quality_flag   text NOT NULL DEFAULT 'ok' CHECK (quality_flag = 'ok' OR quality_flag LIKE 'excluded:%'),
    update_id      integer REFERENCES data_updates (update_id),
    loaded_at      timestamptz NOT NULL DEFAULT now(),
    FOREIGN KEY (indicator_id, unit_code) REFERENCES indicators (indicator_id, unit_code),
    FOREIGN KEY (indicator_id, frequency) REFERENCES indicators (indicator_id, frequency),
    FOREIGN KEY (period_id, frequency) REFERENCES reporting_periods (period_id, frequency),
    UNIQUE (indicator_id, period_id)
);

CREATE TABLE bank_financials (
    bank_financial_id bigserial PRIMARY KEY,
    institution_id    text NOT NULL REFERENCES financial_institutions (institution_id),
    report_id         text NOT NULL,
    basis             text NOT NULL CHECK (basis IN ('boz_s92_regulatory', 'ifrs_audited_summary', 'ifrs_annual_report')),
    entity            text NOT NULL CHECK (entity IN ('bank', 'group')),
    period_end        date NOT NULL,
    field             text NOT NULL,
    value             double precision NOT NULL,
    unit_code         text NOT NULL REFERENCES units (unit_code),
    page              integer,
    evidence          text NOT NULL,
    source_url        text NOT NULL,
    verified          boolean NOT NULL DEFAULT false,
    update_id         integer REFERENCES data_updates (update_id),
    UNIQUE (report_id, period_end, field)
);

-- Views (migration 0003)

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
