-- =============================================================================
-- CogniStream ClickHouse OLAP Schema
-- Optimized for high-throughput time-series developer activity analytics.
-- =============================================================================

CREATE DATABASE IF NOT EXISTS cognistream;

-- 1. Unified Developer Activity Events (Core Fact Table)
CREATE TABLE IF NOT EXISTS cognistream.developer_activity_events
(
    event_id          String,
    developer_id      LowCardinality(String),
    team_id           LowCardinality(String),
    source            LowCardinality(String),
    event_type        LowCardinality(String),
    timestamp         DateTime64(3, 'UTC'),
    event_date        Date MATERIALIZED toDate(timestamp),
    application       LowCardinality(String),
    session_id        Nullable(String),
    duration_seconds  Float64 DEFAULT 0.0,
    is_mock           UInt8 DEFAULT 0,
    metadata          String DEFAULT '{}',
    ingested_at       DateTime DEFAULT now()
)
ENGINE = ReplacingMergeTree(ingested_at)
PARTITION BY toYYYYMM(timestamp)
ORDER BY (team_id, developer_id, timestamp, event_id);

-- 2. Source-Specific Tables (Optimized for Source-Level Drilldowns)
CREATE TABLE IF NOT EXISTS cognistream.github_events
(
    event_id          String,
    developer_id      LowCardinality(String),
    team_id           LowCardinality(String),
    event_type        LowCardinality(String),
    timestamp         DateTime64(3, 'UTC'),
    repo              LowCardinality(String),
    action            LowCardinality(String),
    commit_count      UInt32 DEFAULT 0,
    is_mock           UInt8 DEFAULT 0,
    ingested_at       DateTime DEFAULT now()
)
ENGINE = ReplacingMergeTree(ingested_at)
PARTITION BY toYYYYMM(timestamp)
ORDER BY (developer_id, repo, timestamp, event_id);

CREATE TABLE IF NOT EXISTS cognistream.jira_events
(
    event_id          String,
    developer_id      LowCardinality(String),
    team_id           LowCardinality(String),
    event_type        LowCardinality(String),
    timestamp         DateTime64(3, 'UTC'),
    issue_key         String,
    project_key       LowCardinality(String),
    issue_type        LowCardinality(String),
    from_status       LowCardinality(String),
    to_status         LowCardinality(String),
    is_mock           UInt8 DEFAULT 0,
    ingested_at       DateTime DEFAULT now()
)
ENGINE = ReplacingMergeTree(ingested_at)
PARTITION BY toYYYYMM(timestamp)
ORDER BY (developer_id, project_key, timestamp, event_id);

CREATE TABLE IF NOT EXISTS cognistream.slack_events
(
    event_id          String,
    developer_id      LowCardinality(String),
    team_id           LowCardinality(String),
    event_type        LowCardinality(String),
    timestamp         DateTime64(3, 'UTC'),
    channel_id        LowCardinality(String),
    channel_name      LowCardinality(String),
    subtype           LowCardinality(String),
    content_redacted  UInt8 DEFAULT 1,
    is_mock           UInt8 DEFAULT 0,
    ingested_at       DateTime DEFAULT now()
)
ENGINE = ReplacingMergeTree(ingested_at)
PARTITION BY toYYYYMM(timestamp)
ORDER BY (developer_id, channel_id, timestamp, event_id);

CREATE TABLE IF NOT EXISTS cognistream.ide_activity_events
(
    event_id          String,
    developer_id      LowCardinality(String),
    team_id           LowCardinality(String),
    event_type        LowCardinality(String),
    timestamp         DateTime64(3, 'UTC'),
    application       LowCardinality(String),
    project           LowCardinality(String),
    language          LowCardinality(String),
    duration_seconds  Float64 DEFAULT 0.0,
    session_id        Nullable(String),
    is_mock           UInt8 DEFAULT 0,
    ingested_at       DateTime DEFAULT now()
)
ENGINE = ReplacingMergeTree(ingested_at)
PARTITION BY toYYYYMM(timestamp)
ORDER BY (developer_id, application, timestamp, event_id);

-- 3. Flow-State Sessions Table (Populated by Week 3 Flow-State Engine)
CREATE TABLE IF NOT EXISTS cognistream.flow_sessions
(
    session_id            String,
    developer_id          LowCardinality(String),
    team_id               LowCardinality(String),
    session_date          Date,
    start_time            DateTime64(3, 'UTC'),
    end_time              DateTime64(3, 'UTC'),
    duration_minutes      Float64,
    is_uninterrupted_flow UInt8,
    interruption_count    UInt32 DEFAULT 0,
    interruption_sources  Array(String),
    is_mock               UInt8 DEFAULT 0,
    computed_at           DateTime DEFAULT now()
)
ENGINE = ReplacingMergeTree(computed_at)
PARTITION BY toYYYYMM(session_date)
ORDER BY (team_id, developer_id, start_time, session_id);

-- 4. Daily Aggregated Developer Metrics (Serves Dashboard & API Queries)
CREATE TABLE IF NOT EXISTS cognistream.daily_developer_metrics
(
    metric_date                Date,
    developer_id               LowCardinality(String),
    team_id                    LowCardinality(String),
    total_events               UInt32,
    ide_hours                  Float64,
    commits_count              UInt32,
    pr_reviews_count           UInt32,
    jira_transitions_count     UInt32,
    slack_interruptions_count  UInt32,
    app_switches_count         UInt32,
    focus_hours                Float64 DEFAULT 0.0,
    disrupted_hours            Float64 DEFAULT 0.0,
    flow_sessions_count        UInt32 DEFAULT 0,
    avg_flow_session_minutes   Float64 DEFAULT 0.0,
    context_switching_tax_pct  Float64 DEFAULT 0.0,
    focus_efficiency_pct       Float64 DEFAULT 0.0,
    is_mock                    UInt8 DEFAULT 0,
    computed_at                DateTime DEFAULT now()
)
ENGINE = ReplacingMergeTree(computed_at)
PARTITION BY toYYYYMM(metric_date)
ORDER BY (team_id, developer_id, metric_date);
