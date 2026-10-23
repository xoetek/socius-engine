---
description: Implementer remediation — fix only the auditor's findings
argument-hint: "[gate]"
---
Read `docs/engineering/TASKS.md` and `docs/engineering/AUDIT_REPORT.md`.

Remediate only the findings in the audit report for ${1:-the active gate}. Do not add features and
do not re-implement completed work. Run the relevant tests, lint, mypy and `make audit`; update
`docs/engineering/AUDIT_ANSWERS.md` with the remediation evidence; commit the feature branch.

Do not edit `TASKS.md`, `BACKLOG.md`, or `AUDIT_REPORT.md`; do not merge or push.
