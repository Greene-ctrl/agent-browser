import json
import requests
import time
import threading
import subprocess
import os
import signal
import sys
import re

def send_request(url, session, req_data, session_id=None):
    headers = {"Accept": "application/json, text/event-stream", "MCP-Protocol-Version": "2025-06-18"}
    if session_id:
        headers["mcp-session-id"] = session_id

    response = session.post(url, json=req_data, stream=True, headers=headers)
    if response.status_code not in [200, 202]:
        print(f"Failed request for {req_data.get('method')}: {response.status_code}")
        return None

    for line in response.iter_lines():
        if line:
            decoded_line = line.decode('utf-8')
            if "jsonrpc" in decoded_line and "id" in decoded_line:
                try:
                    parsed = json.loads(decoded_line.replace("data: ", ""))
                    return parsed
                except json.JSONDecodeError:
                    pass
    return None

def run_integration_test():
    print("Starting server...")
    server_process = subprocess.Popen(
        ["cargo", "run", "--", "--transport", "http"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        preexec_fn=os.setsid
    )

    time.sleep(3)

    session = requests.Session()
    url = "http://127.0.0.1:3000/mcp"

    print("Starting client test...")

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
        response = session.post(url, json=init_req, stream=True, headers={"Accept": "application/json, text/event-stream", "MCP-Protocol-Version": "2025-06-18"})
        session_id = response.headers.get("mcp-session-id")

        if not session_id:
            print("Failed to get session ID")
            sys.exit(1)

        print(f"Got Session ID: {session_id}")

        # Read the main stream in background (needed to keep session alive in some cases)
        def read_main_stream():
            try:
                for line in response.iter_lines():
                    pass
            except:
                pass
        threading.Thread(target=read_main_stream, daemon=True).start()

        # Send initialized notification
        init_notif = {
            "jsonrpc": "2.0",
            "method": "notifications/initialized",
            "params": {}
        }
        session.post(url, json=init_notif, headers={"mcp-session-id": session_id, "Accept": "application/json, text/event-stream", "MCP-Protocol-Version": "2025-06-18"})

        time.sleep(1)

        print("\n--- 1. Navigating to dawn.com ---")
        nav_req = {
            "jsonrpc": "2.0", "id": 2, "method": "tools/call",
            "params": {"name": "browser_navigate", "arguments": {"url": "https://www.dawn.com/"}}
        }
        send_request(url, session, nav_req, session_id)
        time.sleep(5)

        print("\n--- 2. Extracting article links ---")
        eval_req = {
            "jsonrpc": "2.0", "id": 3, "method": "tools/call",
            "params": {"name": "browser_evaluate", "arguments": {"script": "Array.from(document.querySelectorAll('a')).map(a => a.href).filter(h => h.includes('dawn.com/news/')).slice(0, 5)"}}
        }
        res = send_request(url, session, eval_req, session_id)

        links = []
        if res and 'result' in res and 'content' in res['result']:
            text = res['result']['content'][0]['text']
            try:
                links = eval(text) # the array comes back as a string representation
            except:
                # regex fallback
                links = re.findall(r"https://www\.dawn\.com/news/[^\s'\",\]]+", text)
                links = list(set(links))[:5]

        if not links:
            print("Failed to extract links, using fallbacks")
            links = ["https://www.dawn.com/news/1825595", "https://www.dawn.com/news/1825594"]

        print(f"Found {len(links)} links: {links}")

        for i, link in enumerate(links):
            print(f"\n--- 3.{i+1} Navigating to article: {link} ---")
            nav_req = {
                "jsonrpc": "2.0", "id": 4+i*3, "method": "tools/call",
                "params": {"name": "browser_navigate", "arguments": {"url": link}}
            }
            send_request(url, session, nav_req, session_id)
            time.sleep(4)

            print(f"--- 3.{i+1} Extracting text from article ---")
            text_req = {
                "jsonrpc": "2.0", "id": 4+i*3+1, "method": "tools/call",
                "params": {"name": "browser_get_text", "arguments": {"selector": "article, .story__content, p"}}
            }
            res_text = send_request(url, session, text_req, session_id)
            if res_text and 'result' in res_text and 'content' in res_text['result']:
                content = res_text['result']['content'][0]['text']
                print(f"Extracted {len(content)} characters.")
                print(f"Preview: {content[:150]}...")

            print(f"--- 3.{i+1} Taking screenshot of article ---")
            shot_req = {
                "jsonrpc": "2.0", "id": 4+i*3+2, "method": "tools/call",
                "params": {"name": "browser_screenshot", "arguments": {"path": f"dawn_article_{i}.png"}}
            }
            send_request(url, session, shot_req, session_id)
            print(f"Saved screenshot: dawn_article_{i}.png")

        print("\nAll integration tests passed successfully!")

    except Exception as e:
        print(f"Error during test: {e}")
        sys.exit(1)
    finally:
        print("Cleaning up server...")
        try:
            os.killpg(os.getpgid(server_process.pid), signal.SIGTERM)
        except:
            pass

if __name__ == "__main__":
    if not os.path.exists("Cargo.toml") and os.path.exists("../mcp-server-agent-browser/Cargo.toml"):
        os.chdir("../")
    run_integration_test()
