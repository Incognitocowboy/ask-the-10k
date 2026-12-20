# Evaluation results

## Retrieval

| Method | Hit@1 | Hit@5 | MRR |
| --- | --- | --- | --- |
| Embedding search only | 23% | 62% | 0.39 |
| Search + re-ranking | 54% | 79% | 0.65 |

39 answerable questions. The right chunk was somewhere in the top 20 search results for 85% of them (the most re-ranking can reach).

## Where re-ranking changed the top 5

| Question | Search rank | Re-ranked rank |
| --- | --- | --- |
| How much did Apple spend on research and development in fiscal 2025? (fixed) | 7 | 2 |
| What was Apple's net income for fiscal 2026? (fixed) | 16 | 1 |
| Which firm audits Apple's financial statements? (fixed) | 10 | 4 |
| What was revenue for Microsoft's Intelligent Cloud segment in fiscal 2024? (fixed) | 6 | 2 |
| Who is Microsoft's independent auditor? (broke) | 3 | 16 |
| How much did Nvidia spend on research and development in fiscal 2026? (fixed) | 19 | 3 |
| What legal proceedings did Apple disclose in its fiscal 2025 annual report? (fixed) | 11 | 1 |
| What products and services did Apple describe in its fiscal 2024 annual report? (fixed) | 14 | 1 |
| How did Nvidia describe its cybersecurity risk management in fiscal 2024? (fixed) | 14 | 2 |

## End-to-end answers

Automatically checked: 21/27 passed.

| Question | Check | Result |
| --- | --- | --- |
| What were Apple's total net sales in fiscal 2026? | contains 478,834 | pass |
| What were Apple's total net sales in fiscal 2024? | contains 391,035 | pass |
| How much revenue did the iPhone generate in fiscal 2026? | contains 254,098 | pass |
| How much did Apple spend on research and development in fiscal 2025? | contains 34,550 | pass |
| What was Apple's net income for fiscal 2026? | contains 132,175 | pass |
| What were Apple's Greater China net sales in fiscal 2026? | contains 82,378 | pass |
| How much did Apple make from Mac sales in fiscal 2025? | contains 33,708 | pass |
| How many full-time employees did Apple have at the end of fiscal 2026? | contains 167,000 | FAIL |
| Which firm audits Apple's financial statements? | contains Ernst & Young | pass |
| What was Microsoft's total revenue in fiscal 2026? | contains 331,839 | pass |
| What was Microsoft's revenue in fiscal year 2024? | contains 245,122 | pass |
| What was Microsoft's net income in fiscal 2025? | contains 101,832 | pass |
| How much did Microsoft spend on research and development in fiscal 2026? | contains 35,562 | pass |
| What was revenue for Microsoft's Intelligent Cloud segment in fiscal 2024? | contains 105,362 | pass |
| How many people did Microsoft employ full time as of June 30, 2026? | contains 223,000 | FAIL |
| Who is Microsoft's independent auditor? | contains Deloitte | FAIL |
| What was Nvidia's revenue in fiscal 2026? | contains 215,938 | pass |
| What was Nvidia's total revenue for fiscal year 2024? | contains 60,922 | pass |
| How much did Nvidia spend on research and development in fiscal 2026? | contains 18,497 | pass |
| What was Nvidia's net income in fiscal 2025? | contains 72,880 | pass |
| How much revenue did Nvidia's Data Center market platform bring in during fiscal 2026? | contains 193,737 | pass |
| What was Nvidia's Gaming revenue in fiscal 2026? | contains 16,042 | FAIL |
| How many employees did Nvidia have at the end of fiscal 2026? | contains 42,000 | FAIL |
| Which accounting firm audits Nvidia? | contains PricewaterhouseCoopers | FAIL |
| What was Tesla's revenue in 2025? | says it couldn't find it | pass |
| What were Apple's total net sales in fiscal 2015? | says it couldn't find it | pass |
| What will Nvidia's revenue be in fiscal 2030? | says it couldn't find it | pass |

All 6 failures were retrieval misses: the right chunk wasn't in the top 5, so Claude said it couldn't find the answer. No answer contained a wrong number.

## Tuning: how many candidates to re-rank

| Candidates re-ranked | Hit@5 | MRR | Time per question (laptop) |
| --- | --- | --- | --- |
| 20 | 79% | 0.65 | 1.6s |
| 50 | 87% | 0.70 | 3.5s |

Re-ranking 50 candidates finds more answers but takes twice as long. The app keeps 20 because it runs on a slower free server.
