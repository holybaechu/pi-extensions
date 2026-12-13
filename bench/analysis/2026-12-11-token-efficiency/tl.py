"""Timeline viewer for edge3.db.

  python -I tl.py runs [--task T] [--source S] [--model M] [--arm A] [--exp E]     list runs (id first)
  python -I tl.py show <run id> [--cmd N] [--res N] [--think N] [--turn I]          one run, turn by turn
      --cmd/--res/--think: chars of command, result and thinking to print (defaults 300/300/0); --turn I prints turn I in full
  python -I tl.py first <run id>                                                    first request: system sections, tools, user prompt sizes
"""
import argparse, os, sqlite3, sys
DB = os.environ.get("EDGE_DB") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "edge3.db")
p = argparse.ArgumentParser()
sub = p.add_subparsers(dest="c", required=True)
a = sub.add_parser("runs")
for f in ("task", "source", "model", "arm", "exp"):
    a.add_argument("--" + f)
b = sub.add_parser("show")
b.add_argument("run", type=int); b.add_argument("--cmd", type=int, default=300); b.add_argument("--res", type=int, default=300)
b.add_argument("--think", type=int, default=0); b.add_argument("--turn", type=int)
c = sub.add_parser("first"); c.add_argument("run", type=int)
args = p.parse_args()
db = sqlite3.connect(DB)
sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def clip(s, n):
    s = (s or "").replace("\r", "")
    if n < 0 or len(s) <= n:
        return s
    h = n * 2 // 3
    return s[:h] + f" …[{len(s) - n} chars]… " + s[len(s) - (n - h):]


if args.c == "runs":
    where, vals = [], []
    for f in ("task", "source", "model", "arm", "exp"):
        v = getattr(args, f)
        if v:
            where.append(f"{f} like ?"); vals.append(f"%{v}%")
    q = "select id, exp, model, arm, task, rep, status, round(cost,4), turns, n_calls, round(agent_sec), t_output, t_write, result_chars from runs"
    if where:
        q += " where " + " and ".join(where)
    print("id | exp | model | arm | task | rep | status | cost | turns | calls | agent_sec | out_tok | write_tok | result_chars")
    for r in db.execute(q + " order by task, model, arm, rep", vals):
        print(" | ".join(str(x) for x in r))
elif args.c == "first":
    r = db.execute("select exp, model, arm, task, rep, system_chars, tools_chars, user_chars, trial_dir from runs where id=?", (args.run,)).fetchone()
    print(r)
    for seq, sec, text in db.execute("select seq, section, text from system where run=? order by seq", (args.run,)):
        print(f"--- seq {seq} {sec} ({len(text)} chars)\n{clip(text, 1500)}")
else:
    r = db.execute("select exp, model, arm, task, source, rep, status, cost, turns, n_calls, agent_sec, c_output, c_read, c_write, c_warm, trial_dir, session from runs where id=?", (args.run,)).fetchone()
    print("run %d: %s %s %s %s (%s) rep %d %s  cost $%.4f  turns %d calls %d agent_sec %.0f\n  cost split: output $%.4f cache-read $%.4f cache-write $%.4f warm $%.4f\n  trial_dir %s\n  session %s" % ((args.run,) + r))
    for idx, ts, ms, i, o, cr, cw, cost, th, tx, thc, txc in db.execute("select idx, ts, model_ms, input, output, cache_read, cache_write, cost, thinking, text, thinking_chars, text_chars from turns where run=? order by idx", (args.run,)):
        if args.turn is not None and idx != args.turn:
            continue
        full = args.turn is not None
        print(f"\n== turn {idx}  out {o} tok | cache write {cw} | cache read {cr} | ${cost:.4f} | model {ms} ms | thinking {thc} chars | text {txc} chars")
        if thc and (full or args.think):
            print("  THINK: " + clip(th, -1 if full else args.think))
        if txc:
            print("  TEXT: " + clip(tx, -1 if full else 300))
        for ci, tool, cat, cmd, ac, res, rc, err, ex, tr, tms in db.execute("select idx, tool, cat, cmd, arg_chars, result, result_chars, is_error, exit_code, truncated, tool_ms from calls where run=? and turn=? order by idx", (args.run, idx)):
            flags = " ".join(x for x in ("ERROR" if err else "", f"exit={ex}" if ex else "", "TRUNCATED" if tr else "") if x)
            print(f"  CALL[{ci}] {tool} ({cat}) args {ac} chars, result {rc} chars, {tms} ms {flags}")
            print("    $ " + clip(cmd, -1 if full else args.cmd).replace("\n", "\n      "))
            print("    > " + clip(res, -1 if full else args.res).replace("\n", "\n      "))
