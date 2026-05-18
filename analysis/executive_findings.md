# Executive Findings

## What I Analyzed

I modeled 24 GTM experiments across inbound, outbound, retargeting, reactivation, expansion, and event recovery motions. The scoring pipeline joins experiment outcomes, source events, quality checks, and automation actions.

## Findings

- The highest-ranked experiment is EXP007, a high-lift inbound recovery test that should be monitored because confidence is still below the scale threshold.
- Three experiments are scale ready because they combine strong lift, confidence, system readiness, and limited guardrail issues.
- Several promising tests need instrumentation work before volume increases. The model separates positive lift from true operational readiness.
- The largest repeat blockers are attribution joins, routing completeness, signal freshness, and CRM sync misses.

## Recommendation

Use the priority queue to choose one scale candidate, one instrumentation fix, and one retest each operating cycle. This keeps growth experimentation tied to durable GTM systems instead of isolated campaign wins.
