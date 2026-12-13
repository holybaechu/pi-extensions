"""Load the confirm runs and their Pi sessions into sqlite, with full text: runs, system sections, turns, calls.

Usage: python -I extract2.py <bench dir> <out.db> <runs.jsonl>...
"""
import glob, json, os, re, sqlite3, sys

bench, out, paths = sys.argv[1], sys.argv[2], sys.argv[3:]
if os.path.exists(out):
    os.remove(out)
db = sqlite3.connect(out)
db.executescript("""
create table runs(id integer primary key, exp text, model text, arm text, task text, source text, rep int,
  status text, cost real, turns int, agent_sec real, n_calls int, trial_dir text, session text,
  system_chars int, tools_chars int, user_chars int,
  c_input real, c_output real, c_read real, c_write real, c_warm real, n_warm int,
  t_input int, t_output int, t_read int, t_write int, result_chars int, thinking_chars int, text_chars int);
create table system(run int, seq int, section text, text text);
create table turns(run int, idx int, ts text, model_ms int, input int, output int, cache_read int, cache_write int, cost real,
  c_output real, c_read real, c_write real, n_calls int, stop text, thinking text, text text,
  thinking_chars int, text_chars int, call_chars int);
create table calls(run int, turn int, idx int, tool text, cat text, cmd text, args_json text, arg_chars int,
  result text, result_chars int, is_error int, exit_code int, truncated int, tool_ms int, shellmode int, discovery int);
create index calls_run on calls(run, turn, idx);
create index turns_run on turns(run, idx);
""")

READ = re.compile(r"(^|[\s;|&(])(cat|sed\s+-n|head|tail|nl|less|awk|wc|jq|xxd|od)\b")
SEARCH = re.compile(r"(^|[\s;|&(])(grep|rg|find|ls|tree|fd|git\s+grep)\b")
EDIT = re.compile(r"(sed\s+-i|perl\s+-[a-z]*i|>\s*[\w./-]+\.\w+|tee\s|python3?\s+-\s*<<|python3?\s+<<|apply_patch|git\s+apply|patch\s+-|\.write_text|\.write\(|open\([^)]*['\"]w|tools\.(edit|write)\()")
TEST = re.compile(r"(mvn|gradle|gradlew|pytest|go\s+test|go\s+build|go\s+vet|cargo|npm\s+(run|test)|npx|pnpm|yarn|make\b|tsc\b|node\s|python3?\s+-m\s+(pytest|unittest)|javac|java\s|uv\s+run)")
GIT = re.compile(r"(^|[\s;|&(])git\s+(diff|status|log|show|stash|checkout|blame)")
SHELLMODE = re.compile(r"(?:^|[\s;|&(`$])shellmode\s")
DISCOVERY = re.compile(r"shellmode\s+\S+\s+(--list|--help)|shellmode\s+--list|shellmode\s+\S+\s+\S+\s+--help|describeNamespace|describeTool|searchTools")


def category(tool, text):
    """A rough regex label, first match wins. Unreliable for codemode scripts and for compound shell commands."""
    if tool == "read":
        return "read"
    if tool in ("edit", "write"):
        return "edit"
    if tool.startswith("mcp__"):
        return "mcp"
    t = text or ""
    if SHELLMODE.search(t) or "tools.mcp__" in t:
        return "mcp"
    if EDIT.search(t):
        return "edit"
    if TEST.search(t):
        return "test"
    if GIT.search(t):
        return "git"
    if SEARCH.search(t):
        return "search"
    if READ.search(t):
        return "read"
    return "other"


def text_of(content):
    if isinstance(content, str):
        return content
    return "".join(c.get("text", "") for c in content or [] if isinstance(c, dict))


for path in paths:
    exp = os.path.basename(os.path.dirname(path))
    for line in open(path, encoding="utf-8"):
        r = json.loads(line)
        sessions = sorted(glob.glob(os.path.join(bench, r["trial_dir"], "agent", "pi", "sessions", "*.jsonl")))
        cur = db.execute(
            "insert into runs(exp, model, arm, task, source, rep, status, cost, turns, agent_sec, trial_dir, session) values (?,?,?,?,?,?,?,?,?,?,?,?)",
            (exp, r["model"].split("-")[1], r["arm"], r["task"], r["source"], r["rep"], r["status"], r["cost_usd"],
             r["turns"], r["agent_sec"], os.path.join(bench, r["trial_dir"]).replace("\\", "/"),
             sessions[0].replace("\\", "/") if sessions else None))
        rid = cur.lastrowid
        agg = dict(c_input=0, c_output=0, c_read=0, c_write=0, c_warm=0, n_warm=0, t_input=0, t_output=0, t_read=0, t_write=0,
                   result_chars=0, thinking_chars=0, text_chars=0, n_calls=0, system_chars=0, tools_chars=0, user_chars=0)
        pending, turn, seq = {}, -1, 0
        for s in sessions:
            for raw in open(s, encoding="utf-8"):
                e = json.loads(raw)
                if e.get("type") == "usage":
                    agg["c_warm"] += ((e.get("usage") or {}).get("cost") or {}).get("total", 0) or 0
                    agg["n_warm"] += 1
                    continue
                m = e.get("message") or {}
                role = m.get("role")
                if role == "system":
                    sec = m.get("sections") or {}
                    for k, v in sec.items():
                        if isinstance(v, str):
                            db.execute("insert into system values (?,?,?,?)", (rid, seq, k, v))
                    tools = m.get("toolsAdded")
                    if tools:
                        db.execute("insert into system values (?,?,?,?)", (rid, seq, "toolsAdded", json.dumps(tools)))
                    if seq == 0:
                        agg["system_chars"] = sum(len(v) for v in sec.values() if isinstance(v, str)) or len(text_of(m.get("content")))
                        agg["tools_chars"] = len(json.dumps(tools)) if tools else 0
                    seq += 1
                elif role == "user":
                    t = text_of(m.get("content"))
                    db.execute("insert into system values (?,?,?,?)", (rid, seq, "user", t))
                    agg["user_chars"] += len(t)
                    seq += 1
                elif role == "assistant":
                    turn += 1
                    u = m.get("usage") or {}
                    c = u.get("cost") or {}
                    blocks = m.get("content") or []
                    calls = [b for b in blocks if b.get("type") == "toolCall"]
                    th = "\n".join(b.get("thinking", "") or "" for b in blocks if b.get("type") == "thinking")
                    tx = "\n".join(b.get("text", "") or "" for b in blocks if b.get("type") == "text")
                    cc = sum(len(json.dumps(b.get("arguments"))) for b in calls)
                    db.execute("insert into turns values (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                               (rid, turn, e.get("timestamp"), m.get("durationMs"), u.get("input", 0), u.get("output", 0),
                                u.get("cacheRead", 0), u.get("cacheWrite", 0), c.get("total", 0), c.get("output", 0),
                                c.get("cacheRead", 0), c.get("cacheWrite", 0), len(calls), m.get("stopReason"), th, tx,
                                len(th), len(tx), cc))
                    for k, f in (("c_input", "input"), ("c_output", "output"), ("c_read", "cacheRead"), ("c_write", "cacheWrite")):
                        agg[k] += c.get(f, 0) or 0
                    for k, f in (("t_input", "input"), ("t_output", "output"), ("t_read", "cacheRead"), ("t_write", "cacheWrite")):
                        agg[k] += u.get(f, 0) or 0
                    agg["thinking_chars"] += len(th)
                    agg["text_chars"] += len(tx)
                    for i, b in enumerate(calls):
                        args = b.get("arguments")
                        if isinstance(args, str):
                            try:
                                args = json.loads(args)
                            except ValueError:
                                args = {"raw": args}
                        a = args or {}
                        cmd = a.get("command") or a.get("code") or a.get("path") or json.dumps(args)
                        pending[b.get("id")] = (turn, i, b.get("name", ""), cmd if isinstance(cmd, str) else json.dumps(cmd), json.dumps(args))
                        agg["n_calls"] += 1
                elif role == "toolResult":
                    info = pending.pop(m.get("toolCallId"), None)
                    if not info:
                        continue
                    t, i, tool, cmd, args_json = info
                    res = text_of(m.get("content"))
                    agg["result_chars"] += len(res)
                    ex = re.search(r"(?:exit code|Command exited with code)\s*:?\s*(\d+)", res)
                    trunc = int(bool(re.search(r"Output (truncated|cut)|\[truncated|Full output|full output (is |saved )?(in|to)|lines? omitted|chars? omitted", res)))
                    db.execute("insert into calls values (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                               (rid, t, i, tool, category(tool, cmd), cmd, args_json, len(args_json), res, len(res),
                                int(bool(m.get("isError"))), int(ex.group(1)) if ex else None, trunc, m.get("durationMs"),
                                len(SHELLMODE.findall(cmd)), int(bool(DISCOVERY.search(cmd)))))
        db.execute("update runs set " + ", ".join(f"{k}=?" for k in agg) + " where id=?", (*agg.values(), rid))
db.commit()
for row in db.execute("select exp, arm, count(*), round(sum(cost),2), round(sum(c_output+c_read+c_write+c_input+c_warm),2), sum(n_calls), sum(turns) from runs group by exp, arm"):
    print(row)
print("unmatched session:", db.execute("select count(*) from runs where session is null").fetchone())
