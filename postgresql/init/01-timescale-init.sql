-- Enable TimescaleDB extension
CREATE EXTENSION IF NOT EXISTS timescaledb CASCADE;

-- Create hypertable for device_metrics
SELECT create_hypertable(
    'device_metrics', 
    'timestamp',
    chunk_time_interval => INTERVAL '1 day'
);

-- Create indexes for better performance
CREATE INDEX IF NOT EXISTS idx_device_metrics_device_id_timestamp 
ON device_metrics (device_id, timestamp DESC);

CREATE INDEX IF NOT EXISTS idx_device_metrics_metric_name_timestamp 
ON device_metrics (metric_name, timestamp DESC);

CREATE INDEX IF NOT EXISTS idx_device_metrics_timestamp 
ON device_metrics (timestamp DESC);

-- Create continuous aggregates
CREATE MATERIALIZED VIEW IF NOT EXISTS metrics_1h
WITH (timescaledb.continuous) AS
SELECT
    device_id,
    metric_name,
    time_bucket('1 hour', timestamp) AS bucket,
    avg(metric_value) as avg_value,
    min(metric_value) as min_value,
    max(metric_value) as max_value,
    count(*) as count
FROM device_metrics
GROUP BY device_id, metric_name, bucket
WITH NO DATA;

CREATE MATERIALIZED VIEW IF NOT EXISTS metrics_1d
WITH (timescaledb.continuous) AS
SELECT
    device_id,
    metric_name,
    time_bucket('1 day', timestamp) AS bucket,
    avg(metric_value) as avg_value,
    min(metric_value) as min_value,
    max(metric_value) as max_value,
    count(*) as count
FROM device_metrics
GROUP BY device_id, metric_name, bucket
WITH NO DATA;

-- Add policies for continuous aggregates
SELECT add_continuous_aggregate_policy('metrics_1h',
    start_offset => INTERVAL '1 month',
    end_offset => INTERVAL '1 hour',
    schedule_interval => INTERVAL '1 hour');

SELECT add_continuous_aggregate_policy('metrics_1d',
    start_offset => INTERVAL '3 months',
    end_offset => INTERVAL '1 day',
    schedule_interval => INTERVAL '1 day');

-- Add retention policy
SELECT add_retention_policy('device_metrics', INTERVAL '30 days');

-- Create function to get device health
CREATE OR REPLACE FUNCTION get_device_health(device_id integer)
RETURNS TABLE(
    status text,
    last_seen timestamp,
    metrics_count bigint,
    avg_response_time double precision
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        CASE 
            WHEN MAX(dm.timestamp) > NOW() - INTERVAL '5 minutes' THEN 'online'
            WHEN MAX(dm.timestamp) > NOW() - INTERVAL '15 minutes' THEN 'warning'
            ELSE 'offline'
        END as status,
        MAX(dm.timestamp) as last_seen,
        COUNT(dm.id) as metrics_count,
        AVG(ds.response_time) as avg_response_time
    FROM device_metrics dm
    LEFT JOIN device_status ds ON dm.device_id = ds.device_id
    WHERE dm.device_id = $1
    GROUP BY dm.device_id;
END;
$$ LANGUAGE plpgsql;