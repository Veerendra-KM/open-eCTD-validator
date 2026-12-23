# Profile rule effective-date gate

The profile execution engine checks a rule's declared `effective_date` before
dispatching its handler. A rule whose effective date is later than the
evaluation date is recorded as `skipped_not_yet_effective`; its handler is not
called and no pass/fail result is claimed.

The default evaluation date is the machine's local calendar date. Automated
tests and reproducible evaluations may supply `options["as_of_date"]` as a
Python `date` or ISO `YYYY-MM-DD` string.

For the FDA eCTD v4.0 profile, US-eCTD4-560 and US-eCTD4-561 declare
2027-01-16. They therefore remain inactive before that date and become
eligible on that date. Eligibility is not evidence of regulatory compliance:
the existing handlers still have local-history scope and do not independently
attest that all authority-transmitted sequences were admitted. Complete
application-history admission and end-to-end verification remain separate
requirements.
