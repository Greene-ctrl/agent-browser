with open("mcp-server-agent-browser/vendor/rmcp/src/transport/streamable_http_server/tower.rs", "r") as f:
    lines = f.readlines()

new_lines = []
skip = False
for line in lines:
    if "let _ = session_manager" in line and ".close_session(&session_id)" in lines[lines.index(line)+1]:
        new_lines.append(line.replace("let _ = session_manager", "// let _ = session_manager"))
        skip = True
    elif skip and "});" in line:
        new_lines.append(line.replace("});", "// });"))
        skip = False
    elif skip:
        new_lines.append("// " + line)
    else:
        new_lines.append(line)

with open("mcp-server-agent-browser/vendor/rmcp/src/transport/streamable_http_server/tower.rs", "w") as f:
    f.writelines(new_lines)
