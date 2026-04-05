import json
import requests
import time
import threading
import sys
import os

# Global success flag
success_navigate = False
success_screenshot = False

def run_integration_test():
    global success_navigate, success_screenshot

    url = "http://127.0.0.1:3000/mcp"

    print("Starting client test against running server...")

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

    try:
        response = requests.post(url, json=init_req, stream=True, headers={"Accept": "application/json, text/event-stream", "MCP-Protocol-Version": "2025-06-18"})

        session_id = response.headers.get("mcp-session-id")

        if not session_id:
            print("Failed to get session ID")
            sys.exit(1)

        print(f"Acquired Session ID: {session_id}")

        def read_stream():
            global success_navigate, success_screenshot
            try:
                for line in response.iter_lines():
                    if line:
                        decoded_line = line.decode('utf-8')
                        print("RECV:", decoded_line) # added for debugging
                        if "jsonrpc" in decoded_line and "id" in decoded_line:
                            try:
                                parsed = json.loads(decoded_line.replace("data: ", ""))
                                if parsed.get("id") == 2:
                                    print(f"[Success] Received browser_navigate response")
                                    success_navigate = True
                                elif parsed.get("id") == 3:
                                    print(f"[Success] Received browser_screenshot response")
                                    success_screenshot = True
                            except json.JSONDecodeError:
                                pass
            except Exception as e:
                print(f"Stream reading error: {e}")

        # Start reading the stream in background
        reader_thread = threading.Thread(target=read_stream, daemon=True)
        reader_thread.start()

        time.sleep(2)
        print(f"Sending browser_navigate...")
        nav_req = {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {
                "name": "browser_navigate",
                "arguments": {
                    "url": "https://www.dawn.com/"
                }
            }
        }
        res = requests.post(url, json=nav_req, headers={"mcp-session-id": session_id, "Accept": "application/json, text/event-stream", "MCP-Protocol-Version": "2025-06-18"})
        if res.status_code != 200 and res.status_code != 202:
            print(f"Failed to send browser_navigate: {res.status_code} {res.text}")
        else:
            print(f"browser_navigate POST returned {res.status_code}")

        start_time = time.time()
        while time.time() - start_time < 40 and not success_navigate:
            time.sleep(0.5)

        if success_navigate:
            time.sleep(10)
            print(f"Sending browser_screenshot...")
            shot_req = {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {
                    "name": "browser_screenshot",
                    "arguments": {
                        "path": "test_screenshot.png"
                    }
                }
            }
            res2 = requests.post(url, json=shot_req, headers={"mcp-session-id": session_id, "Accept": "application/json, text/event-stream", "MCP-Protocol-Version": "2025-06-18"})
            if res2.status_code != 200 and res2.status_code != 202:
                print(f"Failed to send browser_screenshot: {res2.status_code} {res2.text}")
            else:
                print(f"browser_screenshot POST returned {res2.status_code}")

            start_time = time.time()
            while time.time() - start_time < 40 and not success_screenshot:
                time.sleep(0.5)

            if success_screenshot:
                print("\nAll integration tests passed successfully!")

    except Exception as e:
        print(f"Error during test: {e}")
        sys.exit(1)

    if not (success_navigate and success_screenshot):
        sys.exit(1)

if __name__ == "__main__":
    if not os.path.exists("Cargo.toml") and os.path.exists("../mcp-server-agent-browser/Cargo.toml"):
        os.chdir("../")
    run_integration_test()
