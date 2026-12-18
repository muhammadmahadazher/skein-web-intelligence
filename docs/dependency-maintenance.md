# Dependency maintenance

React, React DOM, and React Server Components use matching versions. Dependabot
groups them with their types across production and development dependencies.
Updating the server renderer separately previously caused `npm ci` to fail
with a React peer dependency conflict.
The runtime and tooling groups explicitly exclude the React stack as well,
so no overlapping group can split those packages. Python uses Dependabot's
native `uv` ecosystem so updates maintain both the manifest and `uv.lock`.
A separate typing group includes pre-1.0 typing releases; regenerate `uv.lock`
whenever changing `pyproject.toml` and verify with `uv lock --check`.

Keep pytest and its auto-loaded plugins compatible. The dev dependencies
require AnyIO >=4.15.1 because older plugins import pytest's deprecated
`CallSpec2` alias and fail before collection under pytest 9.2 with `-W error`
([upstream issue](https://github.com/agronholm/anyio/issues/1271)). Update the
plugin and lockfile together; do not disable warnings-as-errors or plugin
loading to make dependency PRs green.
Both async fixture and test event-loop scopes are explicitly `function`,
so tests stay isolated and pytest-asyncio default changes cannot silently
alter their lifetime. Dependency policy tests enforce that choice.

ESLint 9 and TypeScript 6 remain pinned to the versions supported by the current
Next lint plugins. Major upgrades require checking the peer dependency graph,
lint, types, production build, and rendered application tests together.

Security overrides for fast-uri, fflate, PostCSS, and sharp select patched
versions within the upstream major line. Reevaluate them when parent packages
adopt the fixes. Lockfile updates must pass the dependency-security workflow;
do not force installs with `--legacy-peer-deps` or weaken the audit gate.

The minimatch override is deliberately limited to vulnerable modern versions
(`>=7 <11.0.10`) for GHSA-g3hv-75wg-m249, GHSA-cf2h-pxjq-68xw,
GHSA-c859-jr93-m5j4 and GHSA-3924-r96c-gp9w. It upgrades the TypeScript parser's
modern dependency while leaving legacy callable v3 consumers unchanged.
The patched major supports the existing Node toolchain. Regression tests
exercise both installed interfaces and the preprocessing amplification bound
in a timeout- and memory-bounded child process. Reevaluate the override when
typescript-eslint adopts the patched major upstream.

The cross-spawn and terser overrides keep vulnerable 7.x and 5.x versions,
respectively, on patched releases (7.1.1 and 5.51.3). These address Windows
command/argument injection and source-map data disclosure. Keep the scoped
overrides until parent dependency ranges resolve safely without them.
Semver 6.3.2 and 7.8.6 retain each consumer's major version and address
GHSA-rfgr-cjwv-66j6.

`tools/braces-safe` is a local MIT-licensed defense-in-depth nesting guard.
The advisory that prompted it was withdrawn on 2026-10-23. Its
[patch rationale](../tools/braces-safe/PATCH.md) and
executable regression tests are part of the maintenance contract. The existing
brace-expansion compatibility override has a separate purpose: it delegates
to the registry alias `brace-expansion-core` pinned to upstream 5.0.12. That
release fixes recursive and quadratic parsing advisories while retaining
the aggregate output-size guard. The obsolete vendored cores are removed;
the registry alias is represented in the audit graph. Local patches are not
assessed by npm audit, so a green audit must be
paired with their tests and review.

Rust lockfile updates must respect Cargo.toml's minimum Rust version. The TLS
and trust-store dependencies must be patched together. The unused SQLx MySQL
and SQLite drivers were removed; Rust audits run without advisory exceptions.
Keep serde_json at 1.0.157 or newer for RUSTSEC-2026-0649, RUSTSEC-2026-0650
and RUSTSEC-2026-0659.

CI, security, CodeQL, and Pages workflows must pass on the merged main commit.
Close superseded dependency PRs only after their updates have landed in a
verified maintenance change.
