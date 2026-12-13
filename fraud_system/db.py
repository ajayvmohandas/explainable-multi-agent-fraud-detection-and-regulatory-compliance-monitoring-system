from sqlalchemy import (Boolean, Column, DateTime, ForeignKey, Index, Integer, MetaData,
                        String, Table, Text, UniqueConstraint, create_engine, make_url)
from sqlalchemy.dialects.postgresql import JSONB

from .config import DATABASE_URL

metadata = MetaData()
payload = JSONB(none_as_null=True)


def uid():
    return Column("id", String(36), primary_key=True)


def timestamp(name, nullable=False):
    return Column(name, DateTime(timezone=True), nullable=nullable)


users = Table("app_users", metadata, Column("username", String(80), primary_key=True),
              Column("password", String(160), nullable=False), Column("role", String(32), nullable=False))
sessions = Table("app_sessions", metadata, Column("token", String(64), primary_key=True),
                 Column("username", ForeignKey("app_users.username"), nullable=False),
                 Column("csrf", String(64), nullable=False), timestamp("expires_at"))
transactions = Table("transactions", metadata, uid(), Column("source", String(32), nullable=False),
                     Column("source_id", String(100), nullable=False), Column("source_time", Integer, nullable=False),
                     Column("fingerprint", String(64), nullable=False), Column("snapshot", payload, nullable=False),
                     timestamp("created_at"), UniqueConstraint("source", "source_id"))
cases = Table("cases", metadata, uid(), Column("transaction_id", ForeignKey("transactions.id"), nullable=False, unique=True),
              Column("status", String(32), nullable=False), Column("version", Integer, nullable=False),
              Column("assignee", String(80)), Column("disposition", String(32)), timestamp("created_at"))
jobs = Table("jobs", metadata, uid(), Column("kind", String(24), nullable=False), Column("status", String(24), nullable=False),
             Column("body", payload, nullable=False), Column("result", payload), Column("bundle", String(24), nullable=False),
             Column("owner", String(80), nullable=False), Column("attempt", Integer, nullable=False),
             Column("checkpoint", Integer, nullable=False), Column("completed", Integer, nullable=False),
             Column("quarantined", Integer, nullable=False), Column("failed", Integer, nullable=False),
             Column("error", String(80)), Column("lease", String(36)), timestamp("lease_until", True),
             timestamp("created_at"), timestamp("updated_at"))
runs = Table("case_runs", metadata, uid(), Column("case_id", ForeignKey("cases.id"), nullable=False),
             Column("job_id", ForeignKey("jobs.id"), nullable=False), Column("ordinal", Integer, nullable=False),
             Column("bundle", String(24), nullable=False), Column("mode", String(16), nullable=False),
             Column("status", String(24), nullable=False), Column("risk_band", String(24)),
             Column("fraud_flag", Boolean), Column("assessment", payload), Column("explanation", payload),
             Column("explanation_status", String(24), nullable=False), timestamp("created_at"),
             UniqueConstraint("job_id", "ordinal"))
events = Table("evidence_events", metadata, uid(), Column("run_id", ForeignKey("case_runs.id"), nullable=False),
               Column("sequence", Integer, nullable=False), Column("entry", payload, nullable=False),
               UniqueConstraint("run_id", "sequence"))
alerts = Table("alerts", metadata, uid(), Column("run_id", ForeignKey("case_runs.id"), nullable=False, unique=True),
               Column("case_id", ForeignKey("cases.id"), nullable=False), Column("severity", String(16), nullable=False),
               Column("findings", payload, nullable=False), timestamp("created_at"))
reviews = Table("reviews", metadata, uid(), Column("case_id", ForeignKey("cases.id"), nullable=False),
                Column("run_id", ForeignKey("case_runs.id")), Column("case_version", Integer, nullable=False),
                Column("actor", String(80), nullable=False), Column("action", String(24), nullable=False),
                Column("reason", Text, nullable=False), Column("disposition", String(32)),
                Column("evidence_ids", payload, nullable=False), timestamp("created_at"),
                UniqueConstraint("case_id", "case_version"))
reports = Table("reports", metadata, uid(), Column("case_id", ForeignKey("cases.id"), nullable=False),
                Column("run_id", ForeignKey("case_runs.id"), nullable=False), Column("version", Integer, nullable=False),
                Column("status", String(24), nullable=False), Column("kind", String(24), nullable=False),
                Column("packet", payload), Column("content", payload), Column("validation", payload),
                Column("approved_by", String(80)), timestamp("approved_at", True), timestamp("created_at"),
                UniqueConstraint("case_id", "version"))
mutations = Table("request_keys", metadata, Column("actor", String(80), primary_key=True),
                  Column("route", String(220), primary_key=True), Column("key", String(100), primary_key=True),
                  Column("fingerprint", String(64), nullable=False), Column("result", payload), timestamp("created_at"))
quarantine = Table("quarantined_records", metadata, Column("job_id", ForeignKey("jobs.id"), primary_key=True),
                   Column("ordinal", Integer, primary_key=True), Column("source_id", String(100), nullable=False),
                   Column("reason", String(80), nullable=False))
workers = Table("worker_status", metadata, Column("bundle", String(24), primary_key=True),
                Column("status", String(24), nullable=False), Column("detail", String(120)), timestamp("updated_at"))

Index("ix_job_claim", jobs.c.status, jobs.c.bundle, jobs.c.created_at)
Index("ix_run_case_time", runs.c.case_id, runs.c.created_at)
Index("ix_run_filters", runs.c.mode, runs.c.risk_band, runs.c.fraud_flag)
Index("ix_transaction_scope", transactions.c.source, transactions.c.source_time)
Index("ix_alert_scope", alerts.c.severity, alerts.c.created_at)

database_url = make_url(DATABASE_URL)
if database_url.get_backend_name() != "postgresql":
    raise ValueError("FRAUD_DATABASE_URL must point to a PostgreSQL database")
if database_url.drivername == "postgresql":
    database_url = database_url.set(drivername="postgresql+psycopg")
engine = create_engine(database_url, pool_pre_ping=True)
