# Handoff: refund status webhook

## What the webhook must respect

Payment events, refund state changes among them, travel on Kafka: Demo Payments adopted it as its payment event bus (ADR-0001, in the domain bundle at `../..`). The webhook takes the refund state changes from that bus. The payments service needs 7-day retention of its events.
