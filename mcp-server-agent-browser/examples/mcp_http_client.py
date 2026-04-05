import json
import requests
import time
import threading

def run_client():
    session = requests.Session()
    url = "http://127.0.0.1:3000/mcp"

    # Wait for the server to start
    time.sleep(1)

    print("Starting client...")

    init_req = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": "2025-03-26",
            "capabilities": {},
            "clientInfo": {
                "name": "test-client",
                "version": "1.0.0"
            }
        }
    }

    print(f"Sending request: {json.dumps(init_req)}")

    try:
        response = session.post(url, json=init_req, stream=True, headers={"Accept": "application/json, text/event-stream", "MCP-Protocol-Version": "2025-06-18"})

        print(f"Response status: {response.status_code}")
        print(f"Response headers: {response.headers}")

        session_id = response.headers.get("mcp-session-id")
        print(f"Received session ID: {session_id}")

        if not session_id:
            print("Failed to get session ID. Checking body...")
            for line in response.iter_lines():
                if line:
                    print(line.decode('utf-8'))
            return

        print("Reading SSE stream...")
        for line in response.iter_lines():
            if line:
                decoded_line = line.decode('utf-8')
                print(f"Received SSE line: {decoded_line}")

                if "result" in decoded_line and "protocolVersion" in decoded_line:
                    print("Initialization successful, sending a tool call in 1s...")

                    def send_tool_call():
                        time.sleep(1)
                        tool_req = {
                            "jsonrpc": "2.0",
                            "id": 2,
                            "method": "tools/call",
                            "params": {
                                "name": "browser_status",
                                "arguments": {}
                            }
                        }
                        print(f"Sending tool call: {json.dumps(tool_req)}")
                        res = session.post(url, json=tool_req, headers={"mcp-session-id": session_id, "Accept": "application/json, text/event-stream"})
                        print(f"Tool call response: {res.status_code}")
                        if res.status_code == 200 or res.status_code == 202:
                            print("Tool call sent. Checking response...")
                            print(res.text)

                    threading.Thread(target=send_tool_call).start()

    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    run_client()
