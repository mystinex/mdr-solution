# Runtime configuration instances

This folder holds **versioned JSON configuration instances** (for example
risk-scoring defaults, detection-content configs, consolidation policy and
notification throttle settings). It is intentionally empty in F2 until the
owning domain plans add their configs.

Rules:

- Every config must validate against an approved Gate 3 schema in `contracts/`
  through `mdr_foundation.config.ConfigLoader`; services never hand-parse
  configs.
- Configs carry a version field. The field name is contract-specific, e.g.
  `config_version` (risk scoring), `version` (detection content) or
  `policy_version` (consolidation policy).
- Cache keys are tenant-scoped:
  `tenant:{tenant_id}:cfg:{resource}:{version}` with a 5-minute default TTL.
- Use a platform tenant id (for example `platform`) for global defaults.

Example:

```python
from mdr_foundation.config import ConfigLoader

loader = ConfigLoader()
document = await loader.load(
    "configs/risk-scoring/default.json",
    schema_path="pipeline/risk/scoring-config.schema.json",
    resource="risk-scoring",
    tenant_id="tenant-acme-001",
    version_field="config_version",
)
```
