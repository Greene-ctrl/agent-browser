with open("mcp-server-agent-browser/vendor/rmcp/src/transport/streamable_http_server/tower.rs", "r") as f:
    content = f.read()

content = content.replace("let _ = service.waiting().await;", "tracing::info!(\"Waiting for service...\"); let _ = service.waiting().await; tracing::info!(\"Service waiting completed.\");")

with open("mcp-server-agent-browser/vendor/rmcp/src/transport/streamable_http_server/tower.rs", "w") as f:
    f.write(content)
