# Database Connection Timeout Runbook

## Symptoms

- Application logs report HikariPool connection acquisition or connection timeout errors.
- Requests that depend on the database become slow or fail.
- The connection pool is at or near its maximum active connection count.
- Database CPU, connection count, or query latency may be elevated.

## Resolution steps

1. Check application and database metrics for active, idle, and pending connections, plus query latency and database capacity.
2. Identify slow or blocked queries and inspect recent deployments or traffic changes that may have increased connection demand.
3. Confirm the database is reachable and has not reached its connection limit.
4. If a query or transaction is holding connections too long, resolve the underlying query/transaction issue before changing pool size.
5. Review HikariCP settings such as `maximumPoolSize`, `connectionTimeout`, and `maxLifetime` against database limits and the number of application replicas. Change them cautiously; increasing the pool can overload the database.
6. After addressing the cause, verify that pending connection requests fall, pool usage recovers, and application latency returns to normal.
7. If timeouts persist or the database is unhealthy, escalate to the database owner with timestamps, affected services, and relevant metrics.
