import json, os, subprocess, sys, threading, queue, time

NODE = SERVER = TEMP = None
class MCP:
    def __init__(self, toolset="full"):
        env = os.environ.copy()
        env["PREMIERE_TEMP_DIR"] = TEMP
        env["PREMIERE_MCP_TOOLSET"] = toolset
        self.proc = subprocess.Popen(
            [NODE, SERVER], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, env=env, text=True, encoding="utf-8", errors="replace",
            bufsize=1, cwd=os.path.dirname(SERVER),
        )
        self.q = queue.Queue()
        self._id = 0
        threading.Thread(target=self._reader, daemon=True).start()
        threading.Thread(target=self._errreader, daemon=True).start()
        self.request("initialize", {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {"name": "raz-podcast-reels", "version": "1.0"},
        })
        self.notify("notifications/initialized", {})

    def _reader(self):
        for line in self.proc.stdout:
            line = line.strip()
            if not line:
                continue
            try:
                self.q.put(json.loads(line))
            except Exception:
                self.q.put({"_raw": line})

    def _errreader(self):
        for line in self.proc.stderr:
            pass

    def notify(self, method, params):
        msg = {"jsonrpc": "2.0", "method": method, "params": params}
        self.proc.stdin.write(json.dumps(msg) + "\n")
        self.proc.stdin.flush()

    def request(self, method, params, timeout=12):
        self._id += 1
        rid = self._id
        msg = {"jsonrpc": "2.0", "id": rid, "method": method, "params": params}
        self.proc.stdin.write(json.dumps(msg) + "\n")
        self.proc.stdin.flush()
        end = time.time() + timeout
        while time.time() < end:
            try:
                item = self.q.get(timeout=max(0.1, end - time.time()))
            except queue.Empty:
                break
            if item.get("id") == rid:
                if "error" in item:
                    raise RuntimeError(json.dumps(item["error"])[:2000])
                return item.get("result")
            self.q.put(item) if False else None
        raise TimeoutError(f"MCP timeout waiting for {method}")

    def call(self, name, arguments=None, timeout=240):
        if name not in ("verify_premiere_connection","list_sequences","get_active_sequence","get_full_sequence_info","get_sequence_settings","get_sequence_in_out_points","find_project_item_by_name","check_offline_media","get_footage_interpretation"):
            raise PermissionError("read only")
        res = self.request("tools/call", {"name": name, "arguments": arguments or {}}, timeout=timeout)
        return res

    def close(self):
        try:
            self.proc.stdin.close()
        except Exception:
            pass
        try:
            self.proc.terminate()
        except Exception:
            pass


def text_of(res):
    out = []
    for c in res.get("content", []):
        if c.get("type") == "text":
            out.append(c.get("text", ""))
    return "\n".join(out)
