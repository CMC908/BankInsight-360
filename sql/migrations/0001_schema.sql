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
