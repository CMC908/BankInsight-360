"""SQLAlchemy Core table definitions mirroring sql/migrations (used for typed inserts and reads).

The SQL files are the authority for constraints; these objects describe columns so Python code does
not hard-code column lists in several places.
"""

from __future__ import annotations

from sqlalchemy import Boolean, Column, Date, DateTime, Float, ForeignKey, Integer, MetaData, Numeric, String, Table, Text

metadata = MetaData(schema="bankinsight")

units = Table("units", metadata,
              Column("unit_code", Text, primary_key=True), Column("label", Text, nullable=False),
              Column("kind", Text, nullable=False), Column("scale", Numeric, nullable=False),
              Column("currency", Text))

data_sources = Table("data_sources", metadata,
                     Column("source_id", Text, primary_key=True), Column("name", Text, nullable=False),
                     Column("publisher", Text), Column("url", Text, nullable=False), Column("landing_page", Text),
                     Column("access_method", Text), Column("licence", Text, nullable=False),
                     Column("frequency", Text), Column("methodology", Text), Column("reliability", Text))

indicators = Table("indicators", metadata,
                   Column("indicator_id", Text, primary_key=True), Column("name", Text, nullable=False),
                   Column("category", Text, nullable=False),
                   Column("unit_code", Text, ForeignKey("bankinsight.units.unit_code"), nullable=False),
                   Column("frequency", String(1), nullable=False),
                   Column("source_id", Text, ForeignKey("bankinsight.data_sources.source_id"), nullable=False),
                   Column("status", Text, nullable=False), Column("is_derived", Boolean, nullable=False),
                   Column("description", Text), Column("formula", Text), Column("limitation", Text))

reporting_periods = Table("reporting_periods", metadata,
                          Column("period_id", Integer, primary_key=True), Column("frequency", String(1)),
                          Column("label", Text), Column("period_start", Date), Column("period_end", Date))

financial_institutions = Table("financial_institutions", metadata,
                               Column("institution_id", Text, primary_key=True), Column("name", Text),
                               Column("institution_type", Text), Column("website", Text))

data_updates = Table("data_updates", metadata,
                     Column("update_id", Integer, primary_key=True), Column("started_at", DateTime(timezone=True)),
                     Column("finished_at", DateTime(timezone=True)), Column("status", Text),
                     Column("observations_loaded", Integer), Column("details", Text))

observations = Table("observations", metadata,
                     Column("observation_id", Integer, primary_key=True), Column("indicator_id", Text),
                     Column("unit_code", Text), Column("frequency", String(1)), Column("period_id", Integer),
                     Column("value", Float), Column("source_series", Text), Column("note", Text),
                     Column("quality_flag", Text), Column("update_id", Integer),
                     Column("loaded_at", DateTime(timezone=True)))

bank_financials = Table("bank_financials", metadata,
                        Column("bank_financial_id", Integer, primary_key=True), Column("institution_id", Text),
                        Column("report_id", Text), Column("basis", Text), Column("entity", Text),
                        Column("period_end", Date), Column("field", Text), Column("value", Float),
                        Column("unit_code", Text), Column("page", Integer), Column("evidence", Text),
                        Column("source_url", Text), Column("verified", Boolean), Column("update_id", Integer))
