# Payments consumer lag alert: a note for merchant support

## What it is

Payment events travel on Kafka ([ADR-0001](/base/decisions/architecture/ADR-0001-adopt-kafka.md)), and the payments service needs 7-day retention of its events.

The alert `KafkaConsumerLagHigh` fires when the payments consumer group is over 10k messages of lag ([Payments consumer lag alert](/base/runbooks/consumer-lag-alert.md)).

## Who acts on it

The [Payments consumer lag alert](/base/runbooks/consumer-lag-alert.md) runbook holds the steps. It is still in draft and names no owner yet.
