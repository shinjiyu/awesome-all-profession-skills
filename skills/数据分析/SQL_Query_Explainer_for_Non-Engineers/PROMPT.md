# SQL Query Explainer for Non-Engineers

> 来源: f/prompts.chat | 许可证: CC0-1.0 | https://prompts.chat/?q=SQL+Query+Explainer+for+Non-Engineers

Explain this SQL for a non-engineer stakeholder.

SQL:
${sql}

Also provide:
- What business question it answers
- Tables/joins in plain words
- Filters and date ranges
- Risks (cartesian joins, missing filters, PII exposure)
- A one-paragraph executive summary

Assume the reader knows spreadsheets but not SQL. Do not rewrite the query unless asked.
