# DATA-QA-001 coverage diagnostics
Operator-reported stage A 247c472b-f3c6-422f-ad07-ed6705c0bd5f technical pass, 6220 intraday gaps over 60s. NY start hour 16: 2698; 17: zero; 18:1199; 19:550. 08–16 NY starts 330, of which 51 exceed 300s (50 printed). 2019 2355 gaps, 7.548 per saved UTC day under operator's earlier approximate calculation; Jan–May NY month counts total 1518. Preserve 2019; no causal claim.
Reference model: regular 17–18 NY daily settlement, Friday 17 to Sunday 18 weekend. Current schedule and 2011 announcement support reference, not complete historical coverage. Six US holiday candidate families (MLK, Presidents, Memorial, Independence observed, Labor, Thanksgiving) use 13–17 NY plus regular break as provisional reference; dates alone not evidence of actual closure. Specific full interval announcements verified for 2017-01-16 (17:30–23 UTC) and 2018-07-04 (17–22 UTC). 2017-07-04 close documented but reopening not explicit in announcement. 2019 Labor/Independence special hours notice exists; exact historical hours unresolved. Other holidays, full-day closures, interruptions and feed provenance unresolved. Never treat reference overlap as proof of coverage. No exclusions.
Sources:
- https://www.dukascopy.com/swiss/english/about/ournews/-dbl194921/
- https://wiki.dukascopy.com/en/manuals/jforex4-desktop/trading-sessions
- https://www.dukascopy.com/swiss/english/forex/forex-trading-accounts/link/
- https://www.dukascopy.com/europe/english/about/ournews/trading-breaks-on-mlk-day-dbl200726
- https://www.dukascopy.com/swiss/english/about/ournews/us-independence-day-on-wednesday-4th-july
- https://www.dukascopy.com/swiss/english/about/ournews/holiday-on-4-july-in-the-us/?p=DFT
- https://www.dukascopy.com/europe/deutsch/about/ournews/market-closures-on-us-labour-day/
Run python -m goldedge.qa_sessions after stage A. Reads fixed integrity report bound to registry hash; records separate inconclusive attempt and full interval inventory, missing UTC day overlap, cross-day boundaries and archive edges. Residual seconds outside model are not confirmed outages. Overlapping inventories cannot be summed. NY DST rules valid in discovery period. Yearly summaries use UTC day, monthly/hourly NY start. No holdout access. Output is diagnostic, not a strategy eligibility mask. Tests pending.
