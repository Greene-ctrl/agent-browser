# HTTP Transport Integration with rmcp 1.3.0 and axum

## Overview
This document explains the adaptations made to support the HTTP transport via `axum` routing for the `mcp-server-agent-browser` server using the `rmcp` 1.3.0 crate.

## Issues Addressed
1. **Abstraction Level Mismatch:**
   The `StreamableHttpService` from the `rmcp` crate implements the `tower::Service` trait to handle individual HTTP requests. However, `axum::serve()` expects a type that implements the `MakeService` trait (a factory for creating services per connection).
   *Solution:* We leveraged the `axum::Router::nest_service()` method which takes any `tower::Service` and implicitly implements the necessary `MakeService` traits internally, effectively acting as an adapter.

2. **Session Initialization & Client Constraints:**
   The `rmcp` Streamable HTTP protocol operates over SSE (Server-Sent Events) and mandates strict adherence to its request framing format:
   - Initial requests (`initialize`) **MUST** specify HTTP headers like `Accept: application/json, text/event-stream`.
   - The first request triggers an SSE stream as its response and injects the assigned `Mcp-Session-Id` header.
   - Subsequent `tools/call` JSON-RPC messages (e.g., via `POST`) **MUST** include this matching `Mcp-Session-Id` HTTP header to resolve internally with the server-side router.

3. **Cargo Integration Upgrades:**
   Migrated `Cargo.toml` to:
   - `rmcp = { version = "1.3", features = ["server", "transport-io", "transport-streamable-http-server"] }`
   - Added missing networking and adapter dependencies (`tower`, `tower-http`, and `axum = "0.8"`).

## Example Client Usage
To interact with the HTTP MCP transport, consider the client script implemented in `examples/mcp_http_client.py`. Below is the workflow pattern required to properly engage with the protocol:

1. **Send Initialize Message (Start the SSE Session)**
   Send a `POST` request to `/mcp` carrying your `initialize` JSON-RPC payload. Ensure `Accept: application/json, text/event-stream` is in the headers. Read the returned `mcp-session-id`.

2. **Maintain Open Stream**
   The server holds the connection open, streaming lines (`data: {...}`). Since it's a persistent session stream, read it dynamically on a background thread.

3. **Perform Subsequent MCP Calls**
   All further JSON-RPC calls (`tools/call`, `resources/list`, etc.) should be new `POST` requests to `/mcp` containing the previously acquired `mcp-session-id` in the headers.

---

*Note: You must have the `agent-browser` CLI installed for full tool resolution `cargo install agent-browser && agent-browser install`.*
