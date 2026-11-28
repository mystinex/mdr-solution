---
name: ocsf-normalization
description: OCSF version pinning, Windows telemetry event class
  mappings, required core fields, immutability, and unmapped data rules.
---

# OCSF Normalization Rules & Constraints

## 1. Silver-to-Gold Normalization Boundary
- Backend normalization consumes validated **Silver JSON** payloads emitted by the endpoint agent (not raw Bronze XML/ETW streams) and produces **Gold OCSF** events before any Event Template or Pattern Template executes.
- Pin to a single project-wide OCSF version (recorded in `metadata.version`) and support multi-OS `device.os` metadata so Windows MVP mappings extend cleanly to Linux, macOS, and server OS families.

- Every normalized OCSF event must populate:
  - `category_uid`, `category_name`
  - `class_uid`, `class_name`
  - `activity_id`, `activity_name`
  - `type_uid` (`class_uid * 100 + activity_id`)
  - `time` (UTC epoch milliseconds) and `timezone_offset` (`0`)
  - `severity_id` and `status_id`
  - `metadata` (`version`, `product`, `uid` = `event_id`)
  - `device` (`uid`, `hostname`, `os`, `ip`)

## 2. Standard Windows Telemetry Mappings
- **Process Creation / Exit:** Process Activity (`class_uid: 1007`)
- **File Create / Modify / Delete:** File System Activity (`class_uid: 1001`)
- **Registry Key / Value Changes:** Registry Activity (`class_uid: 201001`)
- **TCP/UDP Connections:** Network Activity (`class_uid: 4001`)
- **DNS Queries:** DNS Activity (`class_uid: 4003`)
- **Logon / Auth Events:** Authentication (`class_uid: 3002`)
- **Scheduled Tasks / Services:** Scheduled Job Activity (`class_uid: 1006`)

## 3. Immutability & Unmapped Evidence
- Store source Windows attributes without a direct OCSF mapping inside `unmapped` (key-value map) and link the Bronze raw record via `raw_ref` on the outer wrapper.
- Once created at ingestion, the `ocsf_event` object is **strictly immutable** across all downstream stages.
