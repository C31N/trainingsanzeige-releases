# Signed supersession review — TESTONLY

Read-only pilot checker, not a workflow change or promotion authority.
- Explicit pilot-only mode, all four operator inputs supplied together.
- Independently trusted public operator key, distinct from pilot and release; no private key in workflow.
- Format 1 signed JSON: repository, operator_id, target_tag, target_release_id, issued_at, expires_at, retired [{tag, release_id, disposition:"superseded"}]. Exact field set; validity <=7 days; exact observed current non-draft betas above current Stable; target must be newest and immutable.
- Missing/extra/new/replaced identities, duplicate release IDs, expiry, changed disposition or readback, open Hold on ANY involved beta block. No old beta approved.
- Existing manifest, all four asset digests, independent pilot evidence, 48h, current version, rollback and identity verification preserved.
- Unsigned metadata inspection and draft/admin preflight intentionally retain their old fail-closed multi-beta behavior. This public dry-run cannot authorize publication. A separate reviewed admin preflight must handle signed supersession without weakening gates; do not treat successful pilot verification as publication authorization.
- After approval, workflow may materialize ONLY public operator verification key, operator ID, signed JSON and signature in runner-private files from separately managed trusted context, pass explicit pilot-only arguments, and retain read-only token/protected main. No private signing keys, no automatic workflow changes. Operator proof must be refreshed when expired or any release identity changes. The independent real 48h pilot observation and existing six missing context values remain separate prerequisites.

Run python -B test_signed_disposition.py in this directory (OpenSSL 3 available). Tests use generated ephemeral synthetic keys, local fake release metadata and artifact bytes only; no network or production credentials.
