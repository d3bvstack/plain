# Contracts

Shared types, schemas, and interfaces (OpenAPI/protobuf/TS interfaces).
One file per contract module. Referenced as `ctr:<mod>@v<n>`. The file
name is the module. A `## <mod>@v<n>` heading (or `@version` comment)
carries the version. Bump the version on any breaking change.

Edited only by the coordinator (parent). Subagents treat contracts as
read-only truth and escalate (`blk.k: "contract_conflict"`) instead of
editing them.
