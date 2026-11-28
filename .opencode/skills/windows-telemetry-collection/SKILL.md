---
name: windows-telemetry-collection
description: Windows Event Log subscription, real-time ETW trace
  collection, provider filtering, Bronze decoding, and Silver JSON
  enrichment rules.
---

# Windows Telemetry Collection Rules (Event Log & ETW)

## 1. Bronze Capture & Decoding Rules
- **Windows Event Log (`wevtapi`):**
  - Subscribe to targeted channels (`Security`, `Microsoft-Windows-Sysmon/Operational`, `Microsoft-Windows-PowerShell/Operational`, `System`) using structured XML XPath queries to filter noise at the OS boundary.
  - Decode Bronze Event XML / `EvtRender` property values into typed key-value attributes without losing EventID, RecordID, Provider Name/GUID, Channel, Computer, User SID, or UTC `SystemTime`.
- **Event Tracing for Windows (ETW):**
  - Manage dedicated named ETW trace sessions (e.g., `MDR-Agent-Kernel-Process`, `MDR-Agent-DNS`, `MDR-Agent-ThreatIntel`) with explicit provider GUIDs, keywords, and levels.
  - Always stop and clean up stale/orphaned ETW sessions with the same name on startup before calling `StartTrace` to prevent `ERROR_ALREADY_EXISTS` failures.
  - Parse TDH (`TdhGetEventInformation` / `TdhFormatProperty`) payloads safely with bounds checks on buffer lengths.

## 2. Bronze-to-Silver Enrichment & Boundary
- Attach mandatory Silver metadata to every decoded event before queuing:
  - `tenant_id`, `agent_id`, `device_id`, `hostname`, `os_type: "windows"`, `os_version`
  - `event_id` (unique UUID per captured event), `trace_id`, `event_time` (UTC ISO-8601 from OS event timestamp), `collected_at` (agent UTC clock)
  - `source_type` (`"windows_event_log"` | `"etw"`), `source_provider`, `source_channel`, `source_record_id`
  - `raw_bronze_ref` or optional compressed Bronze snippet (when policy enables raw retention) plus `decoded_fields` JSON object.
- **Strict Scope Boundary:** Do **not** map fields into Gold OCSF schemas on the Windows endpoint; backend ingestion owns Silver-to-Gold OCSF normalization.
