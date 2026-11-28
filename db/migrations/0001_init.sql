-- MDR Phase 1 (Windows MVP) forward-only migration 0001_init.sql
-- Projection of contracts/persistence/postgres-schema.manifest.json v0.1.1 (2026-11-28).
-- Forward-only (ADR-0009): never edit an applied migration; add a new one.

BEGIN;

CREATE EXTENSION IF NOT EXISTS vector;

CREATE SCHEMA IF NOT EXISTS mdr;
SET search_path = mdr, public;

-- Reject UPDATE/DELETE on immutable and append-only tables (ADR-0009).
CREATE OR REPLACE FUNCTION mdr.reject_mutation() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  RAISE EXCEPTION 'table % is immutable; % is not permitted', TG_TABLE_NAME, TG_OP
    USING ERRCODE = '55000';
END;
$$;

CREATE TABLE mdr.tenants (
  tenant_id TEXT NOT NULL,
  name TEXT NOT NULL,
  status TEXT NOT NULL,
  region TEXT,
  suspended_at TIMESTAMPTZ,
  offboarded_at TIMESTAMPTZ,
  retention_override_days INTEGER,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT tenants_pk PRIMARY KEY (tenant_id)
);

COMMENT ON TABLE mdr.tenants IS 'Tenant registry and lifecycle state (IAM-001).';

CREATE TABLE mdr.users (
  tenant_id TEXT NOT NULL,
  user_id UUID NOT NULL,
  email VARCHAR(320) NOT NULL,
  display_name TEXT,
  status TEXT NOT NULL,
  roles JSONB NOT NULL,
  password_hash TEXT NOT NULL,
  mfa_enrolled BOOLEAN NOT NULL DEFAULT false,
  failed_login_count INTEGER NOT NULL DEFAULT 0,
  locked_until TIMESTAMPTZ,
  session_epoch INTEGER NOT NULL DEFAULT 0,
  last_login_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT users_pk PRIMARY KEY (tenant_id, user_id),
  CONSTRAINT users_email_unique UNIQUE (tenant_id, email)
);

COMMENT ON TABLE mdr.users IS 'Tenant users and lifecycle state (IAM-003).';

CREATE TABLE mdr.role_catalogue (
  role TEXT NOT NULL,
  description TEXT NOT NULL,
  permissions JSONB NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT role_catalogue_pk PRIMARY KEY (role)
);

COMMENT ON TABLE mdr.role_catalogue IS 'Canonical platform role-to-permission matrix (IAM-004).';

CREATE TABLE mdr.user_sessions (
  tenant_id TEXT NOT NULL,
  session_id UUID NOT NULL,
  user_id UUID NOT NULL,
  refresh_token_hash TEXT NOT NULL,
  session_epoch INTEGER NOT NULL,
  status TEXT NOT NULL,
  issued_at TIMESTAMPTZ NOT NULL,
  expires_at TIMESTAMPTZ NOT NULL,
  revoked_at TIMESTAMPTZ,
  ip_address INET,
  user_agent TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT user_sessions_pk PRIMARY KEY (tenant_id, session_id)
);

COMMENT ON TABLE mdr.user_sessions IS 'Console sessions / refresh-token rotation and revocation (IAM-006).';

CREATE TABLE mdr.mfa_credentials (
  tenant_id TEXT NOT NULL,
  mfa_id UUID NOT NULL,
  user_id UUID NOT NULL,
  method TEXT NOT NULL,
  secret_ref TEXT NOT NULL,
  recovery_codes_hash JSONB NOT NULL,
  enrolled_at TIMESTAMPTZ NOT NULL,
  last_used_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT mfa_credentials_pk PRIMARY KEY (tenant_id, mfa_id)
);

COMMENT ON TABLE mdr.mfa_credentials IS 'TOTP and recovery-code MFA material (IAM-003).';

CREATE TABLE mdr.delegation_grants (
  tenant_id TEXT NOT NULL,
  grant_id UUID NOT NULL,
  msp_user_id TEXT NOT NULL,
  permissions JSONB NOT NULL,
  status TEXT NOT NULL,
  basis TEXT NOT NULL,
  created_by TEXT NOT NULL,
  expires_at TIMESTAMPTZ NOT NULL,
  revoked_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT delegation_grants_pk PRIMARY KEY (tenant_id, grant_id)
);

COMMENT ON TABLE mdr.delegation_grants IS 'MSP delegation grants (IAM-005).';

CREATE TABLE mdr.agent_enrollment_credentials (
  tenant_id TEXT NOT NULL,
  enrollment_id UUID NOT NULL,
  credential_hash TEXT NOT NULL,
  status TEXT NOT NULL,
  issued_by TEXT NOT NULL,
  expires_at TIMESTAMPTZ NOT NULL,
  consumed_at TIMESTAMPTZ,
  consumed_agent_id TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT agent_enrollment_credentials_pk PRIMARY KEY (tenant_id, enrollment_id)
);

COMMENT ON TABLE mdr.agent_enrollment_credentials IS 'Single-use, time-bounded agent enrollment credentials (IAM-002).';

CREATE TABLE mdr.agents (
  tenant_id TEXT NOT NULL,
  agent_id TEXT NOT NULL,
  device_id TEXT NOT NULL,
  hostname TEXT,
  os_type TEXT NOT NULL,
  agent_version VARCHAR(32),
  state TEXT NOT NULL,
  policy_version VARCHAR(32),
  enrolled_at TIMESTAMPTZ NOT NULL,
  last_seen_at TIMESTAMPTZ NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT agents_pk PRIMARY KEY (tenant_id, agent_id),
  CONSTRAINT agents_device_unique UNIQUE (tenant_id, device_id)
);

COMMENT ON TABLE mdr.agents IS 'Endpoint agent registry and connectivity state (AGT/BKD).';

CREATE TABLE mdr.devices (
  tenant_id TEXT NOT NULL,
  device_id TEXT NOT NULL,
  hostname TEXT,
  os_type TEXT NOT NULL,
  os_version TEXT,
  profile JSONB NOT NULL,
  first_seen_at TIMESTAMPTZ NOT NULL,
  last_seen_at TIMESTAMPTZ NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT devices_pk PRIMARY KEY (tenant_id, device_id)
);

COMMENT ON TABLE mdr.devices IS 'Device profile snapshots (AGT-003).';

CREATE TABLE mdr.agent_health_reports (
  tenant_id TEXT NOT NULL,
  report_id UUID NOT NULL,
  agent_id TEXT NOT NULL,
  device_id TEXT NOT NULL,
  reported_at TIMESTAMPTZ NOT NULL,
  health JSONB NOT NULL,
  resource_metrics JSONB NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT agent_health_reports_pk PRIMARY KEY (tenant_id, report_id, reported_at)
) PARTITION BY RANGE (reported_at);

COMMENT ON TABLE mdr.agent_health_reports IS 'Append-only agent health and resource-metric reports.';

CREATE TABLE mdr.gold_events (
  tenant_id TEXT NOT NULL,
  event_id UUID NOT NULL,
  agent_id TEXT NOT NULL,
  device_id TEXT NOT NULL,
  trace_id VARCHAR(64) NOT NULL,
  idempotency_key VARCHAR(256) NOT NULL,
  wrapper_version VARCHAR(16) NOT NULL,
  event_time TIMESTAMPTZ NOT NULL,
  ingest_time TIMESTAMPTZ NOT NULL,
  os_type TEXT NOT NULL,
  device_uid TEXT,
  class_uid INTEGER,
  class_name TEXT,
  activity_id INTEGER,
  severity_id SMALLINT,
  status_id SMALLINT,
  mapping_status TEXT NOT NULL,
  ocsf_version VARCHAR(16) NOT NULL,
  ocsf_event JSONB,
  unmapped JSONB,
  unmapped_reason TEXT,
  source_provenance JSONB NOT NULL,
  pipeline_context JSONB NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT gold_events_pk PRIMARY KEY (tenant_id, event_id, event_time)
) PARTITION BY RANGE (event_time);

COMMENT ON TABLE mdr.gold_events IS 'Immutable Gold OCSF events (system of record; ocsf_event never mutated).';

CREATE TABLE mdr.detection_findings (
  tenant_id TEXT NOT NULL,
  finding_id UUID NOT NULL,
  agent_id TEXT NOT NULL,
  device_id TEXT NOT NULL,
  origin_type TEXT NOT NULL,
  severity_id SMALLINT NOT NULL,
  severity TEXT NOT NULL,
  detection_confidence NUMERIC(4,3) NOT NULL,
  event_ids JSONB NOT NULL,
  rule_refs JSONB NOT NULL,
  evidence_refs JSONB NOT NULL,
  pipeline_context JSONB NOT NULL,
  trace_id VARCHAR(64) NOT NULL,
  idempotency_key VARCHAR(256) NOT NULL,
  detected_at TIMESTAMPTZ NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT detection_findings_pk PRIMARY KEY (tenant_id, finding_id, detected_at)
) PARTITION BY RANGE (detected_at);

COMMENT ON TABLE mdr.detection_findings IS 'Unified DetectionFinding output (single or correlated).';

CREATE TABLE mdr.detection_content_versions (
  content_version_id UUID NOT NULL,
  content_kind TEXT NOT NULL,
  content_id TEXT NOT NULL,
  version VARCHAR(16) NOT NULL,
  scope TEXT NOT NULL,
  tenant_key TEXT NOT NULL DEFAULT '*',
  tenant_id TEXT,
  status TEXT NOT NULL,
  body JSONB NOT NULL,
  checksum VARCHAR(64) NOT NULL,
  created_by TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT detection_content_versions_pk PRIMARY KEY (content_version_id),
  CONSTRAINT detection_content_natural_unique UNIQUE (content_kind, content_id, version, scope, tenant_key)
);

COMMENT ON TABLE mdr.detection_content_versions IS 'Versioned detection content (event/pattern/correlation templates + maps).';

CREATE TABLE mdr.detection_content_activation (
  activation_id UUID NOT NULL,
  content_kind TEXT NOT NULL,
  content_id TEXT NOT NULL,
  scope TEXT NOT NULL,
  tenant_key TEXT NOT NULL DEFAULT '*',
  tenant_id TEXT,
  active_version VARCHAR(16) NOT NULL,
  previous_version VARCHAR(16),
  etag VARCHAR(64) NOT NULL,
  activated_by TEXT NOT NULL,
  activated_at TIMESTAMPTZ NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT detection_content_activation_pk PRIMARY KEY (activation_id),
  CONSTRAINT detection_content_activation_unique UNIQUE (content_kind, content_id, scope, tenant_key)
);

COMMENT ON TABLE mdr.detection_content_activation IS 'Per-scope active-version pointers with optimistic-concurrency etag.';

CREATE TABLE mdr.quarantine_records (
  tenant_id TEXT NOT NULL,
  quarantine_id UUID NOT NULL,
  source_stage TEXT NOT NULL,
  source_stream TEXT NOT NULL,
  consumer_group TEXT NOT NULL,
  failure_category TEXT NOT NULL,
  error_code TEXT NOT NULL,
  error_message TEXT NOT NULL,
  attempt INTEGER NOT NULL DEFAULT 1,
  trace_id VARCHAR(64) NOT NULL,
  idempotency_key VARCHAR(256) NOT NULL,
  original_envelope JSONB NOT NULL,
  quarantine_ref TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT quarantine_records_pk PRIMARY KEY (tenant_id, quarantine_id)
);

COMMENT ON TABLE mdr.quarantine_records IS 'Append-only quarantine of permanently failed pipeline items.';

CREATE TABLE mdr.reprocessing_requests (
  tenant_id TEXT NOT NULL,
  request_id UUID NOT NULL,
  status TEXT NOT NULL,
  scope JSONB NOT NULL,
  target_ocsf_version VARCHAR(16) NOT NULL,
  requested_by TEXT NOT NULL,
  requested_at TIMESTAMPTZ NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT reprocessing_requests_pk PRIMARY KEY (tenant_id, request_id)
);

COMMENT ON TABLE mdr.reprocessing_requests IS 'OCSF/mapping reprocessing requests (ADR-0012).';

CREATE TABLE mdr.reprocessing_results (
  tenant_id TEXT NOT NULL,
  result_id UUID NOT NULL,
  request_id UUID NOT NULL,
  status TEXT NOT NULL,
  processed_count BIGINT NOT NULL DEFAULT 0,
  failed_count BIGINT NOT NULL DEFAULT 0,
  details JSONB NOT NULL,
  completed_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT reprocessing_results_pk PRIMARY KEY (tenant_id, result_id)
);

COMMENT ON TABLE mdr.reprocessing_results IS 'Append-only reprocessing outcomes.';

CREATE TABLE mdr.risk_scores (
  tenant_id TEXT NOT NULL,
  assessment_id UUID NOT NULL,
  event_id UUID NOT NULL,
  finding_id UUID,
  risk_score NUMERIC(5,2) NOT NULL,
  severity_id SMALLINT NOT NULL,
  severity TEXT NOT NULL,
  detection_confidence NUMERIC(4,3) NOT NULL,
  mitre_mapping_confidence NUMERIC(4,3),
  classification_category TEXT NOT NULL,
  classification_reason TEXT NOT NULL,
  factors JSONB NOT NULL,
  config_version VARCHAR(16) NOT NULL,
  trace_id VARCHAR(64) NOT NULL,
  calculated_at TIMESTAMPTZ NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT risk_scores_pk PRIMARY KEY (tenant_id, assessment_id)
);

COMMENT ON TABLE mdr.risk_scores IS 'Deterministic risk scoring output (RSK).';

CREATE TABLE mdr.scoring_configs (
  config_id UUID NOT NULL,
  tenant_key TEXT NOT NULL DEFAULT '*',
  tenant_id TEXT,
  config_version VARCHAR(16) NOT NULL,
  is_active BOOLEAN NOT NULL DEFAULT false,
  config JSONB NOT NULL,
  description TEXT,
  changed_by TEXT NOT NULL,
  changed_at TIMESTAMPTZ NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT scoring_configs_pk PRIMARY KEY (config_id),
  CONSTRAINT scoring_configs_unique UNIQUE (tenant_key, config_version)
);

COMMENT ON TABLE mdr.scoring_configs IS 'Versioned risk scoring configuration (tenant or global default).';

CREATE TABLE mdr.evidence_dedup (
  tenant_id TEXT NOT NULL,
  dedup_id UUID NOT NULL,
  event_id UUID NOT NULL,
  evidence_ref TEXT NOT NULL,
  assessment_id UUID NOT NULL,
  assessment_window_start TIMESTAMPTZ NOT NULL,
  assessment_window_end TIMESTAMPTZ NOT NULL,
  times_counted INTEGER NOT NULL DEFAULT 1,
  first_seen_at TIMESTAMPTZ NOT NULL,
  last_seen_at TIMESTAMPTZ NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT evidence_dedup_pk PRIMARY KEY (tenant_id, dedup_id),
  CONSTRAINT evidence_dedup_unique UNIQUE (tenant_id, event_id, evidence_ref, assessment_window_start)
);

COMMENT ON TABLE mdr.evidence_dedup IS 'Evidence deduplication windows (RSK).';

CREATE TABLE mdr.risk_explanations (
  tenant_id TEXT NOT NULL,
  factor_id UUID NOT NULL,
  assessment_id UUID NOT NULL,
  text TEXT NOT NULL,
  supporting_evidence JSONB NOT NULL,
  attck_ref TEXT,
  confidence NUMERIC(4,3) NOT NULL,
  trace_id VARCHAR(64) NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT risk_explanations_pk PRIMARY KEY (tenant_id, factor_id)
);

COMMENT ON TABLE mdr.risk_explanations IS 'Human-readable risk factor explanations (RSK).';

CREATE TABLE mdr.incidents (
  tenant_id TEXT NOT NULL,
  incident_id UUID NOT NULL,
  status TEXT NOT NULL,
  title TEXT NOT NULL,
  description TEXT,
  severity_id SMALLINT NOT NULL,
  severity TEXT NOT NULL,
  risk_score NUMERIC(5,2) NOT NULL,
  origin_type TEXT NOT NULL,
  classification_category TEXT NOT NULL,
  classification_reason TEXT,
  finding_count INTEGER NOT NULL DEFAULT 1,
  primary_device_id TEXT,
  assignee TEXT,
  false_positive BOOLEAN NOT NULL DEFAULT false,
  false_positive_rationale TEXT,
  resolution TEXT,
  closure_reason TEXT,
  rag_suggested_techniques JSONB NOT NULL,
  confirmed_mitre_techniques JSONB NOT NULL,
  classification_history JSONB NOT NULL,
  timeline JSONB NOT NULL,
  consolidation_policy_version VARCHAR(16),
  severity_mapping_version VARCHAR(16),
  first_seen TIMESTAMPTZ NOT NULL,
  last_seen TIMESTAMPTZ NOT NULL,
  created_by TEXT NOT NULL,
  updated_by TEXT NOT NULL,
  etag VARCHAR(64) NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT incidents_pk PRIMARY KEY (tenant_id, incident_id)
);

COMMENT ON TABLE mdr.incidents IS 'Consolidated actionable incidents (INC).';

CREATE TABLE mdr.incident_findings (
  tenant_id TEXT NOT NULL,
  incident_id UUID NOT NULL,
  finding_id UUID NOT NULL,
  risk_score NUMERIC(5,2) NOT NULL,
  severity_id SMALLINT NOT NULL,
  severity TEXT NOT NULL,
  detection_confidence NUMERIC(4,3) NOT NULL,
  mitre_mapping_confidence NUMERIC(4,3),
  enrichment_status TEXT NOT NULL,
  evidence_ref TEXT,
  origin_type TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT incident_findings_pk PRIMARY KEY (tenant_id, incident_id, finding_id)
);

COMMENT ON TABLE mdr.incident_findings IS 'Immutable incident-to-finding links with risk/severity snapshot.';

CREATE TABLE mdr.incident_timeline (
  tenant_id TEXT NOT NULL,
  incident_id UUID NOT NULL,
  entry_id UUID NOT NULL,
  event_time TIMESTAMPTZ NOT NULL,
  event_type TEXT NOT NULL,
  source TEXT NOT NULL,
  details JSONB NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT incident_timeline_pk PRIMARY KEY (tenant_id, incident_id, entry_id)
);

COMMENT ON TABLE mdr.incident_timeline IS 'Append-only normalized incident timeline entries.';

CREATE TABLE mdr.incident_audit_log (
  tenant_id TEXT NOT NULL,
  audit_id UUID NOT NULL,
  incident_id UUID NOT NULL,
  trace_id VARCHAR(64) NOT NULL,
  event_id UUID,
  operator TEXT NOT NULL,
  action TEXT NOT NULL,
  before_hash TEXT NOT NULL,
  after_hash TEXT NOT NULL,
  prev_hash TEXT,
  entry_hash TEXT NOT NULL,
  details JSONB NOT NULL,
  occurred_at TIMESTAMPTZ NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT incident_audit_log_pk PRIMARY KEY (tenant_id, audit_id)
);

COMMENT ON TABLE mdr.incident_audit_log IS 'Append-only hash-chained incident audit log (INC-003).';

CREATE TABLE mdr.severity_mappings (
  mapping_id UUID NOT NULL,
  tenant_key TEXT NOT NULL DEFAULT '*',
  tenant_id TEXT,
  risk_score_min INTEGER NOT NULL,
  risk_score_max INTEGER NOT NULL,
  severity TEXT NOT NULL,
  mapping_version VARCHAR(16) NOT NULL,
  effective_from TIMESTAMPTZ NOT NULL,
  effective_to TIMESTAMPTZ,
  changed_by TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT severity_mappings_pk PRIMARY KEY (mapping_id),
  CONSTRAINT severity_mappings_unique UNIQUE (tenant_key, mapping_version, risk_score_min)
);

COMMENT ON TABLE mdr.severity_mappings IS 'Risk-score to severity mappings (INC/RSK).';

CREATE TABLE mdr.notifications (
  tenant_id TEXT NOT NULL,
  notification_id UUID NOT NULL,
  incident_id UUID NOT NULL,
  channel_type TEXT NOT NULL,
  title TEXT NOT NULL,
  severity_id SMALLINT NOT NULL,
  severity TEXT NOT NULL,
  risk_score NUMERIC(5,2) NOT NULL,
  payload JSONB NOT NULL,
  status TEXT NOT NULL,
  attempt INTEGER NOT NULL DEFAULT 1,
  error_code TEXT,
  error_message TEXT,
  sent_at TIMESTAMPTZ,
  delivered_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT notifications_pk PRIMARY KEY (tenant_id, notification_id)
);

COMMENT ON TABLE mdr.notifications IS 'Outbound incident notifications (NTF).';

CREATE TABLE mdr.delivery_status (
  tenant_id TEXT NOT NULL,
  status_id UUID NOT NULL,
  notification_id UUID NOT NULL,
  incident_id UUID NOT NULL,
  channel TEXT NOT NULL,
  recipient TEXT NOT NULL,
  status TEXT NOT NULL,
  attempt INTEGER NOT NULL,
  error_code TEXT,
  error_message TEXT,
  attempted_at TIMESTAMPTZ NOT NULL,
  delivered_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT delivery_status_pk PRIMARY KEY (tenant_id, status_id)
);

COMMENT ON TABLE mdr.delivery_status IS 'Immutable per-attempt notification delivery outcomes.';

CREATE TABLE mdr.notification_preferences (
  tenant_id TEXT NOT NULL,
  preference_id UUID NOT NULL,
  severity_filters JSONB NOT NULL,
  channel_filters JSONB NOT NULL,
  recipients JSONB NOT NULL,
  updated_by TEXT NOT NULL,
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT notification_preferences_pk PRIMARY KEY (tenant_id, preference_id),
  CONSTRAINT notification_preferences_tenant_unique UNIQUE (tenant_id)
);

COMMENT ON TABLE mdr.notification_preferences IS 'Per-tenant notification preferences (NTF-006).';

CREATE TABLE mdr.channel_configurations (
  tenant_id TEXT NOT NULL,
  channel_id UUID NOT NULL,
  channel_type TEXT NOT NULL,
  credential_ref TEXT NOT NULL,
  recipients JSONB NOT NULL,
  is_default BOOLEAN NOT NULL DEFAULT false,
  is_enabled BOOLEAN NOT NULL DEFAULT true,
  created_by TEXT NOT NULL,
  updated_by TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT channel_configurations_pk PRIMARY KEY (tenant_id, channel_id)
);

COMMENT ON TABLE mdr.channel_configurations IS 'Per-tenant notification channel configuration (NTF).';

CREATE TABLE mdr.notification_audit_log (
  tenant_id TEXT NOT NULL,
  audit_id UUID NOT NULL,
  incident_id UUID,
  notification_id UUID,
  trace_id VARCHAR(64) NOT NULL,
  event_id UUID,
  operator TEXT NOT NULL,
  action TEXT NOT NULL,
  before_hash TEXT NOT NULL,
  after_hash TEXT NOT NULL,
  prev_hash TEXT,
  entry_hash TEXT NOT NULL,
  details JSONB NOT NULL,
  occurred_at TIMESTAMPTZ NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT notification_audit_log_pk PRIMARY KEY (tenant_id, audit_id)
);

COMMENT ON TABLE mdr.notification_audit_log IS 'Append-only hash-chained notification audit log (NTF-004/005).';

CREATE TABLE mdr.console_notification_log (
  tenant_id TEXT NOT NULL,
  cursor_seq BIGINT NOT NULL GENERATED ALWAYS AS IDENTITY,
  frame_id UUID NOT NULL,
  event_type TEXT NOT NULL,
  resource_id TEXT NOT NULL,
  payload JSONB NOT NULL,
  occurred_at TIMESTAMPTZ NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT console_notification_log_pk PRIMARY KEY (tenant_id, cursor_seq)
);

COMMENT ON TABLE mdr.console_notification_log IS 'Durable console catch-up log with monotonic per-tenant cursor (API-005).';

CREATE TABLE mdr.rag_knowledge_documents (
  document_id UUID NOT NULL,
  knowledge_visibility TEXT NOT NULL,
  tenant_key TEXT NOT NULL DEFAULT '*',
  tenant_id TEXT,
  source TEXT NOT NULL,
  title TEXT NOT NULL,
  attck_data_version VARCHAR(16) NOT NULL,
  content_hash VARCHAR(64) NOT NULL,
  status TEXT NOT NULL,
  ingested_at TIMESTAMPTZ NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT rag_knowledge_documents_pk PRIMARY KEY (document_id),
  CONSTRAINT rag_documents_unique UNIQUE (tenant_key, source, content_hash)
);

COMMENT ON TABLE mdr.rag_knowledge_documents IS 'MITRE ATT&CK knowledge-base documents (ingestion).';

CREATE TABLE mdr.rag_knowledge_chunks (
  chunk_id UUID NOT NULL,
  document_id UUID NOT NULL,
  knowledge_visibility TEXT NOT NULL,
  tenant_key TEXT NOT NULL DEFAULT '*',
  tenant_id TEXT,
  chunk_index INTEGER NOT NULL,
  os_type TEXT,
  content TEXT NOT NULL,
  metadata JSONB NOT NULL,
  embedding VECTOR(768),
  embedding_model VARCHAR(64) NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT rag_knowledge_chunks_pk PRIMARY KEY (chunk_id)
);

COMMENT ON TABLE mdr.rag_knowledge_chunks IS 'Chunked knowledge base with pgvector embeddings (MIT-006).';

CREATE TABLE mdr.rag_enrichment_outputs (
  tenant_id TEXT NOT NULL,
  enrichment_id UUID NOT NULL,
  finding_id UUID,
  incident_id UUID,
  event_id UUID NOT NULL,
  classification_category TEXT NOT NULL,
  classification_reason TEXT NOT NULL,
  output JSONB NOT NULL,
  enrichment_status TEXT NOT NULL,
  model_provider TEXT NOT NULL,
  model_name VARCHAR(64) NOT NULL,
  attck_data_version VARCHAR(16) NOT NULL,
  trace_id VARCHAR(64) NOT NULL,
  generated_at TIMESTAMPTZ NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT rag_enrichment_outputs_pk PRIMARY KEY (tenant_id, enrichment_id)
);

COMMENT ON TABLE mdr.rag_enrichment_outputs IS 'Immutable MITRE RAG enrichment outputs (evidence vs hypothesis).';

CREATE TABLE mdr.data_classifications (
  data_class TEXT NOT NULL,
  sensitivity TEXT NOT NULL,
  default_retention_days INTEGER NOT NULL,
  primary_store TEXT NOT NULL,
  access_policy TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT data_classifications_pk PRIMARY KEY (data_class)
);

COMMENT ON TABLE mdr.data_classifications IS 'Data classification/sensitivity registry (DAT-001).';

CREATE TABLE mdr.retention_policies (
  policy_id UUID NOT NULL,
  tenant_key TEXT NOT NULL DEFAULT '*',
  tenant_id TEXT,
  data_class TEXT NOT NULL,
  retention_days INTEGER NOT NULL,
  action TEXT NOT NULL,
  policy_version VARCHAR(16) NOT NULL,
  is_active BOOLEAN NOT NULL DEFAULT false,
  created_by TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT retention_policies_pk PRIMARY KEY (policy_id),
  CONSTRAINT retention_policies_unique UNIQUE (tenant_key, data_class, policy_version)
);

COMMENT ON TABLE mdr.retention_policies IS 'Versioned retention policy configuration (DAT-002).';

CREATE TABLE mdr.retention_actions (
  tenant_id TEXT NOT NULL,
  action_id UUID NOT NULL,
  data_class TEXT NOT NULL,
  action TEXT NOT NULL,
  policy_version VARCHAR(16) NOT NULL,
  object_count BIGINT NOT NULL DEFAULT 0,
  archive_ref TEXT,
  outcome TEXT NOT NULL,
  occurred_at TIMESTAMPTZ NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT retention_actions_pk PRIMARY KEY (tenant_id, action_id)
);

COMMENT ON TABLE mdr.retention_actions IS 'Append-only retention action log (DAT-002).';

CREATE TABLE mdr.legal_holds (
  tenant_id TEXT NOT NULL,
  hold_id UUID NOT NULL,
  scope_type TEXT NOT NULL,
  scope_ref TEXT,
  reason TEXT NOT NULL,
  status TEXT NOT NULL,
  created_by TEXT NOT NULL,
  review_at TIMESTAMPTZ,
  expires_at TIMESTAMPTZ,
  released_at TIMESTAMPTZ,
  released_by TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT legal_holds_pk PRIMARY KEY (tenant_id, hold_id)
);

COMMENT ON TABLE mdr.legal_holds IS 'Legal hold registry overriding retention/offboarding (DAT-004).';

CREATE TABLE mdr.archive_manifests (
  tenant_id TEXT NOT NULL,
  archive_id UUID NOT NULL,
  data_class TEXT NOT NULL,
  archive_ref TEXT NOT NULL,
  checksum_algorithm TEXT NOT NULL,
  checksum_value TEXT NOT NULL,
  record_count BIGINT NOT NULL DEFAULT 0,
  byte_size BIGINT NOT NULL DEFAULT 0,
  status TEXT NOT NULL,
  archived_at TIMESTAMPTZ NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT archive_manifests_pk PRIMARY KEY (tenant_id, archive_id)
);

COMMENT ON TABLE mdr.archive_manifests IS 'Immutable archive manifests with integrity checksums (DAT-005).';

CREATE TABLE mdr.export_bundles (
  tenant_id TEXT NOT NULL,
  export_id UUID NOT NULL,
  status TEXT NOT NULL,
  scope JSONB NOT NULL,
  manifest_ref TEXT,
  checksum_value TEXT,
  requested_by TEXT NOT NULL,
  requested_at TIMESTAMPTZ NOT NULL,
  completed_at TIMESTAMPTZ,
  expires_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT export_bundles_pk PRIMARY KEY (tenant_id, export_id)
);

COMMENT ON TABLE mdr.export_bundles IS 'Tenant export bundles and portability manifests (DAT-003).';

CREATE TABLE mdr.redaction_rules (
  rule_id UUID NOT NULL,
  tenant_key TEXT NOT NULL DEFAULT '*',
  tenant_id TEXT,
  field_path TEXT NOT NULL,
  strategy TEXT NOT NULL,
  is_active BOOLEAN NOT NULL DEFAULT false,
  rule_version VARCHAR(16) NOT NULL,
  created_by TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT redaction_rules_pk PRIMARY KEY (rule_id),
  CONSTRAINT redaction_rules_unique UNIQUE (tenant_key, field_path, rule_version)
);

COMMENT ON TABLE mdr.redaction_rules IS 'View-layer redaction rules (DAT-004).';

CREATE TABLE mdr.redaction_audit (
  tenant_id TEXT NOT NULL,
  audit_id UUID NOT NULL,
  field_path TEXT NOT NULL,
  strategy TEXT NOT NULL,
  actor TEXT NOT NULL,
  resource_ref TEXT NOT NULL,
  occurred_at TIMESTAMPTZ NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT redaction_audit_pk PRIMARY KEY (tenant_id, audit_id)
);

COMMENT ON TABLE mdr.redaction_audit IS 'Append-only redaction/unmask audit (DAT-004).';

CREATE TABLE mdr.identity_audit_log (
  audit_id UUID NOT NULL,
  tenant_id TEXT,
  actor TEXT NOT NULL,
  action TEXT NOT NULL,
  target TEXT,
  outcome TEXT NOT NULL,
  trace_id VARCHAR(64) NOT NULL,
  before_hash TEXT,
  after_hash TEXT,
  prev_hash TEXT,
  entry_hash TEXT NOT NULL,
  details JSONB NOT NULL,
  occurred_at TIMESTAMPTZ NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT identity_audit_log_pk PRIMARY KEY (audit_id)
);

COMMENT ON TABLE mdr.identity_audit_log IS 'Append-only hash-chained identity/access audit (IAM-008).';

CREATE TABLE mdr.idempotency_records (
  tenant_id TEXT NOT NULL,
  idempotency_key VARCHAR(256) NOT NULL,
  operation TEXT NOT NULL,
  request_hash VARCHAR(64) NOT NULL,
  status TEXT NOT NULL,
  response_code INTEGER,
  response_body JSONB,
  expires_at TIMESTAMPTZ NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT idempotency_records_pk PRIMARY KEY (tenant_id, idempotency_key, operation)
);

COMMENT ON TABLE mdr.idempotency_records IS 'Durable idempotency backstop for mutating API calls (API-008).';

-- Initial monthly partitions (plus a DEFAULT safety partition). Provisioning/retention
-- creates future partitions; detach/archived partitions are dropped by retention (DAT-002).

CREATE TABLE mdr.agent_health_reports_p2026_11 PARTITION OF mdr.agent_health_reports FOR VALUES FROM ('2026-11-01 00:00:00+00') TO ('2026-12-01 00:00:00+00');
CREATE TABLE mdr.agent_health_reports_p2026_12 PARTITION OF mdr.agent_health_reports FOR VALUES FROM ('2026-12-01 00:00:00+00') TO ('2027-01-01 00:00:00+00');
CREATE TABLE mdr.agent_health_reports_p2027_01 PARTITION OF mdr.agent_health_reports FOR VALUES FROM ('2027-01-01 00:00:00+00') TO ('2027-02-01 00:00:00+00');
CREATE TABLE mdr.agent_health_reports_default PARTITION OF mdr.agent_health_reports DEFAULT;

CREATE TABLE mdr.gold_events_p2026_11 PARTITION OF mdr.gold_events FOR VALUES FROM ('2026-11-01 00:00:00+00') TO ('2026-12-01 00:00:00+00');
CREATE TABLE mdr.gold_events_p2026_12 PARTITION OF mdr.gold_events FOR VALUES FROM ('2026-12-01 00:00:00+00') TO ('2027-01-01 00:00:00+00');
CREATE TABLE mdr.gold_events_p2027_01 PARTITION OF mdr.gold_events FOR VALUES FROM ('2027-01-01 00:00:00+00') TO ('2027-02-01 00:00:00+00');
CREATE TABLE mdr.gold_events_default PARTITION OF mdr.gold_events DEFAULT;

CREATE TABLE mdr.detection_findings_p2026_11 PARTITION OF mdr.detection_findings FOR VALUES FROM ('2026-11-01 00:00:00+00') TO ('2026-12-01 00:00:00+00');
CREATE TABLE mdr.detection_findings_p2026_12 PARTITION OF mdr.detection_findings FOR VALUES FROM ('2026-12-01 00:00:00+00') TO ('2027-01-01 00:00:00+00');
CREATE TABLE mdr.detection_findings_p2027_01 PARTITION OF mdr.detection_findings FOR VALUES FROM ('2027-01-01 00:00:00+00') TO ('2027-02-01 00:00:00+00');
CREATE TABLE mdr.detection_findings_default PARTITION OF mdr.detection_findings DEFAULT;

-- Indexes
CREATE INDEX user_sessions_tenant_user ON mdr.user_sessions (tenant_id, user_id, issued_at);
CREATE INDEX mfa_credentials_tenant_user ON mdr.mfa_credentials (tenant_id, user_id);
CREATE INDEX delegation_grants_tenant_msp ON mdr.delegation_grants (tenant_id, msp_user_id, status);
CREATE INDEX agent_enrollment_tenant_status ON mdr.agent_enrollment_credentials (tenant_id, status, expires_at);
CREATE INDEX agents_tenant_state ON mdr.agents (tenant_id, state, last_seen_at);
CREATE INDEX agent_health_tenant_agent_time ON mdr.agent_health_reports (tenant_id, agent_id, reported_at);
CREATE INDEX gold_events_tenant_device_time ON mdr.gold_events (tenant_id, device_id, event_time);
CREATE INDEX gold_events_tenant_class_time ON mdr.gold_events (tenant_id, class_uid, event_time);
CREATE INDEX gold_events_ocsf_gin ON mdr.gold_events USING gin (ocsf_event);
CREATE INDEX detection_findings_tenant_device ON mdr.detection_findings (tenant_id, device_id, detected_at);
CREATE INDEX detection_findings_tenant_severity ON mdr.detection_findings (tenant_id, severity_id, detected_at);
CREATE INDEX quarantine_tenant_stage ON mdr.quarantine_records (tenant_id, source_stage, created_at);
CREATE INDEX risk_scores_tenant_event ON mdr.risk_scores (tenant_id, event_id);
CREATE INDEX risk_scores_tenant_score ON mdr.risk_scores (tenant_id, risk_score);
CREATE INDEX risk_scores_tenant_calculated ON mdr.risk_scores (tenant_id, calculated_at);
CREATE INDEX evidence_dedup_tenant_window ON mdr.evidence_dedup (tenant_id, assessment_window_start, assessment_window_end);
CREATE INDEX incidents_tenant_status ON mdr.incidents (tenant_id, status, updated_at);
CREATE INDEX incidents_tenant_severity ON mdr.incidents (tenant_id, severity_id, updated_at);
CREATE INDEX incidents_tenant_created ON mdr.incidents (tenant_id, created_at);
CREATE INDEX incidents_tenant_risk ON mdr.incidents (tenant_id, risk_score);
CREATE INDEX incidents_tenant_assignee ON mdr.incidents (tenant_id, assignee, updated_at);
CREATE INDEX incident_timeline_tenant_time ON mdr.incident_timeline (tenant_id, incident_id, event_time);
CREATE INDEX incident_audit_tenant_incident ON mdr.incident_audit_log (tenant_id, incident_id, occurred_at);
CREATE INDEX notifications_tenant_incident ON mdr.notifications (tenant_id, incident_id);
CREATE INDEX notifications_tenant_status ON mdr.notifications (tenant_id, status, created_at);
CREATE INDEX delivery_status_tenant_incident ON mdr.delivery_status (tenant_id, incident_id, attempted_at);
CREATE INDEX channel_config_tenant_type ON mdr.channel_configurations (tenant_id, channel_type);
CREATE INDEX notification_audit_tenant_incident ON mdr.notification_audit_log (tenant_id, incident_id, occurred_at);
CREATE INDEX console_notification_tenant_cursor ON mdr.console_notification_log (tenant_id, cursor_seq);
CREATE INDEX rag_chunks_document ON mdr.rag_knowledge_chunks (document_id, chunk_index);
CREATE INDEX rag_chunks_tenant_visibility ON mdr.rag_knowledge_chunks (tenant_key, knowledge_visibility);
CREATE INDEX rag_chunks_embedding_hnsw ON mdr.rag_knowledge_chunks USING hnsw (embedding vector_cosine_ops);
CREATE INDEX rag_enrichment_tenant_event ON mdr.rag_enrichment_outputs (tenant_id, event_id);
CREATE INDEX legal_holds_tenant_status ON mdr.legal_holds (tenant_id, status, created_at);
CREATE INDEX identity_audit_tenant_time ON mdr.identity_audit_log (tenant_id, occurred_at);

-- Foreign keys
ALTER TABLE mdr.incident_findings ADD CONSTRAINT incident_findings_incidents_fk FOREIGN KEY (tenant_id, incident_id) REFERENCES mdr.incidents (tenant_id, incident_id) ON DELETE RESTRICT;
ALTER TABLE mdr.incident_timeline ADD CONSTRAINT incident_timeline_incidents_fk FOREIGN KEY (tenant_id, incident_id) REFERENCES mdr.incidents (tenant_id, incident_id) ON DELETE RESTRICT;
ALTER TABLE mdr.notifications ADD CONSTRAINT notifications_incidents_fk FOREIGN KEY (tenant_id, incident_id) REFERENCES mdr.incidents (tenant_id, incident_id) ON DELETE RESTRICT;
ALTER TABLE mdr.delivery_status ADD CONSTRAINT delivery_status_notifications_fk FOREIGN KEY (tenant_id, notification_id) REFERENCES mdr.notifications (tenant_id, notification_id) ON DELETE RESTRICT;

-- Immutability triggers (reject UPDATE/DELETE)
CREATE TRIGGER role_catalogue_reject_mutation BEFORE UPDATE OR DELETE ON mdr.role_catalogue FOR EACH ROW EXECUTE FUNCTION mdr.reject_mutation();
CREATE TRIGGER agent_health_reports_reject_mutation BEFORE UPDATE OR DELETE ON mdr.agent_health_reports FOR EACH ROW EXECUTE FUNCTION mdr.reject_mutation();
CREATE TRIGGER gold_events_reject_mutation BEFORE UPDATE OR DELETE ON mdr.gold_events FOR EACH ROW EXECUTE FUNCTION mdr.reject_mutation();
CREATE TRIGGER detection_findings_reject_mutation BEFORE UPDATE OR DELETE ON mdr.detection_findings FOR EACH ROW EXECUTE FUNCTION mdr.reject_mutation();
CREATE TRIGGER quarantine_records_reject_mutation BEFORE UPDATE OR DELETE ON mdr.quarantine_records FOR EACH ROW EXECUTE FUNCTION mdr.reject_mutation();
CREATE TRIGGER reprocessing_results_reject_mutation BEFORE UPDATE OR DELETE ON mdr.reprocessing_results FOR EACH ROW EXECUTE FUNCTION mdr.reject_mutation();
CREATE TRIGGER risk_scores_reject_mutation BEFORE UPDATE OR DELETE ON mdr.risk_scores FOR EACH ROW EXECUTE FUNCTION mdr.reject_mutation();
CREATE TRIGGER incident_findings_reject_mutation BEFORE UPDATE OR DELETE ON mdr.incident_findings FOR EACH ROW EXECUTE FUNCTION mdr.reject_mutation();
CREATE TRIGGER incident_timeline_reject_mutation BEFORE UPDATE OR DELETE ON mdr.incident_timeline FOR EACH ROW EXECUTE FUNCTION mdr.reject_mutation();
CREATE TRIGGER incident_audit_log_reject_mutation BEFORE UPDATE OR DELETE ON mdr.incident_audit_log FOR EACH ROW EXECUTE FUNCTION mdr.reject_mutation();
CREATE TRIGGER delivery_status_reject_mutation BEFORE UPDATE OR DELETE ON mdr.delivery_status FOR EACH ROW EXECUTE FUNCTION mdr.reject_mutation();
CREATE TRIGGER notification_audit_log_reject_mutation BEFORE UPDATE OR DELETE ON mdr.notification_audit_log FOR EACH ROW EXECUTE FUNCTION mdr.reject_mutation();
CREATE TRIGGER console_notification_log_reject_mutation BEFORE UPDATE OR DELETE ON mdr.console_notification_log FOR EACH ROW EXECUTE FUNCTION mdr.reject_mutation();
CREATE TRIGGER rag_enrichment_outputs_reject_mutation BEFORE UPDATE OR DELETE ON mdr.rag_enrichment_outputs FOR EACH ROW EXECUTE FUNCTION mdr.reject_mutation();
CREATE TRIGGER data_classifications_reject_mutation BEFORE UPDATE OR DELETE ON mdr.data_classifications FOR EACH ROW EXECUTE FUNCTION mdr.reject_mutation();
CREATE TRIGGER retention_actions_reject_mutation BEFORE UPDATE OR DELETE ON mdr.retention_actions FOR EACH ROW EXECUTE FUNCTION mdr.reject_mutation();
CREATE TRIGGER archive_manifests_reject_mutation BEFORE UPDATE OR DELETE ON mdr.archive_manifests FOR EACH ROW EXECUTE FUNCTION mdr.reject_mutation();
CREATE TRIGGER redaction_audit_reject_mutation BEFORE UPDATE OR DELETE ON mdr.redaction_audit FOR EACH ROW EXECUTE FUNCTION mdr.reject_mutation();
CREATE TRIGGER identity_audit_log_reject_mutation BEFORE UPDATE OR DELETE ON mdr.identity_audit_log FOR EACH ROW EXECUTE FUNCTION mdr.reject_mutation();

-- Append-only hash-chain tables (incident_audit_log, notification_audit_log,
-- identity_audit_log, redaction_audit, quarantine_records, console_notification_log)
-- carry prev_hash/entry_hash columns; entry_hash linkage is written by the
-- application audit writer and verified by offline integrity jobs (DAT-008).

COMMIT;
