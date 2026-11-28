---
name: rust
description: Rust edition, async runtime (Tokio), error handling, safe
  FFI boundaries, Clippy/Cargo tooling, and testing conventions for the
  MDR endpoint agent.
---

# Rust Stack Rules & Guidelines

## 1. Runtime, Tooling & Workspace Layout
- **Edition & Toolchain:** Stable Rust (2021/2024 edition), `tokio` multi-threaded async runtime for network/timer/IPC tasks, `serde` + `serde_json` for Silver JSON serialization, `tracing` for structured JSON diagnostics.
- **Crate / Module Structure:**
  - `crates/agent-core/` — OS-agnostic Silver envelope models (generated/aligned with `contracts/silver/`), bounded queue, batcher, retry policy, and transport client
  - `crates/win-collectors/` — Windows Event Log (`EvtSubscribe`) and ETW (`StartTrace` / `OpenTrace`) collectors behind safe Rust traits
  - `crates/win-service/` — Windows SCM service entrypoints, DPAPI/cert store credential loaders, and binary entrypoint
- **Error Handling:** Use `thiserror` for typed library/domain errors and `anyhow` only at top-level service binaries. Never call `.unwrap()` or `.expect()` in production runtime paths.

## 2. Safety, FFI & Resource Discipline
- **Unsafe Isolation:** Keep every `unsafe` Win32 API (`windows` / `windows-sys` crate) call encapsulated inside dedicated wrapper functions with documented safety invariants and RAII `Drop` handles (`EvtClose`, `CloseTrace`, `ControlTrace`).
- **Non-Blocking Channels:** Decouple OS callback threads (ETW/Event Log) from async Tokio network workers using bounded `tokio::sync::mpsc` channels (`try_send` with drop/spill metrics rather than blocking OS callbacks).

## 3. Canonical Commands
- **Format Check:** `cargo fmt --all -- --check`
- **Lint:** `cargo clippy --workspace --all-targets -- -D warnings`
- **Unit Tests:** `cargo test --workspace --lib`
- **Build Release Binary:** `cargo build --release --locked`
