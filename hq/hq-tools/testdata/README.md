# OS testdata

Minimal forged definitions and casts used by OS-level self-checks when no
instance checkout is present. They mirror the public reference archetypes
(`baseline`, `hqops`) so mediation and cast-constraint checks can run in
this repository alone.

Live operator content belongs in an instance tree (`OAW_INSTANCE_ROOT`).
`lib.paths.resolve_content()` prefers the instance copy, then these fixtures.
