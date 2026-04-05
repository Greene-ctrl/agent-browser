import subprocess
import time
import requests
import threading

def test():
    time.sleep(1)

    url = "http://127.0.0.1:3000/mcp"
    init_req = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": "2025-03-26",
            "capabilities": {},
            "clientInfo": {"name": "test-client", "version": "1.0.0"}
        }
    }

    response = requests.post(url, json=init_req, stream=True, headers={"Accept": "application/json, text/event-stream", "MCP-Protocol-Version": "2025-06-18"})
    session_id = response.headers.get("mcp-session-id")
    print("session:", session_id)

    def read_stream():
        for line in response.iter_lines():
            print("RECV:", line)

    threading.Thread(target=read_stream, daemon=True).start()

    time.sleep(1)

    initialized_req = {
        "jsonrpc": "2.0",
        "method": "notifications/initialized",
        "params": {}
    }
    requests.post(url, json=initialized_req, headers={"mcp-session-id": session_id, "Accept": "application/json, text/event-stream", "MCP-Protocol-Version": "2025-06-18"})
    print("sent initialized")

    nav_req = {
        "jsonrpc": "2.0",
        "id": 2,
        "method": "tools/call",
        "params": {
            "name": "browser_navigate",
            "arguments": {"url": "https://www.dawn.com/"}
        }
    }
    res = requests.post(url, json=nav_req, headers={"mcp-session-id": session_id, "Accept": "application/json, text/event-stream", "MCP-Protocol-Version": "2025-06-18"})
    print("navigate status:", res.status_code)

    time.sleep(15)

test()
