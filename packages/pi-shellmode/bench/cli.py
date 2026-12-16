"""An extension's cost A/B on Harbor. Run `uv run --project bench python bench/cli.py -h`."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from collections import Counter
from dataclasses import asdict, replace
from pathlib import Path

import extension
import harbor_io
import pack
import suite
from arms import CANDIDATE, NAME, PRESETS, describe, named, preset, probe_named
from pi_agent import DEFAULT_TOKEN_FILE, TOKEN_FILE_ENV
from runs import MAX_CONCURRENT
from suite import BENCH, PLAIN, UPSTREAM, Task

JOBS = BENCH / "jobs"
RUNS = BENCH / "runs"
RESULTS = BENCH / "results"
FROZEN = BENCH / "frozen.json"
PACKAGE = "pi-shellmode"
MODELS = ("claude-sonnet-5-5", "claude-opus-5-5")
JUDGE_MODELS = ("claude-opus-5-5", "claude-sonnet-5-5")
DRY_TASKS = ["swe-rebench:teng-lin__notebooklm-py-826", "shellbench:79115d-make-text-note",
             "automationbench:finance-4060", "terminal-bench:cad-model"]
EST_WALL_MIN_PER_RUN = {"swe-rebench": 15, "shellbench": 12, "automationbench": 6, "terminal-bench": 40}


def stamp() -> str:
    return time.strftime("%Y%m%d-%H%M%S")


def find_task(key: str) -> Task:
    source, _, name = key.partition(":")
    for task in [*suite.candidates(source), *suite.confirm(source)]:
        if task.name == name:
            return task
    raise SystemExit(f"{key}: not a candidate or confirm task in suite.toml")


def merge_targets(tasks: list[Task]) -> dict:
    config = suite.load()
    paths, datasets = [], {}
    for task in tasks:
        target = suite.harbor_target(task, config)
        paths += target.get("tasks", [])
        for dataset in target.get("datasets", []):
            entry = datasets.setdefault((dataset["name"], dataset["ref"]), {**dataset, "task_names": []})
            entry["task_names"] += dataset["task_names"]
    return {"tasks": paths, "datasets": list(datasets.values())}


def unfetched(tasks: list[Task]) -> bool:
    """Whether a task's local dir is missing, after naming each such task."""
    missing = [task for task in tasks if task.local_dir is not None and not (task.local_dir / "task.toml").is_file()]
    if missing:
        print(f"not fetched: {', '.join(dict.fromkeys(t.name for t in missing))}. Run `fetch` first.")
    return bool(missing)


def fetch(args: argparse.Namespace) -> int:
    import shellbench

    for path in shellbench.fetch():
        print(f"shellbench: {path.relative_to(BENCH)}")
    section = suite.load()["sources"]["automationbench"]
    command = [os.environ.get("UV", "uv") if part == "uv" else part for part in section["generator"]]
    return subprocess.run(command, cwd=BENCH).returncode


POOLS = {"candidates": ("candidates", suite.candidates), "confirm": ("confirm tasks", suite.confirm)}


def oracle(args: argparse.Namespace) -> int:
    kind, listed = POOLS[args.pool]
    tasks = listed(args.source)
    if not tasks:
        print(f"{args.source}: no {kind} yet")
        return 1
    if args.only:
        if unknown := [name for name in args.only if name not in {task.name for task in tasks}]:
            print(f"not {args.source} {kind}: {', '.join(unknown)}")
            return 1
        tasks = [task for task in tasks if task.name in args.only]
    if unfetched(tasks):
        return 1
    groups = {"verified": [t for t in tasks if not t.judged], "unverified": [t for t in tasks if t.judged]}
    status = 0
    for label, group in groups.items():
        if not group:
            continue
        name = f"oracle-{args.source}-{label}-{stamp()}"
        if args.show:
            job_dir = Path(args.show)
            if not job_dir.name.startswith(f"oracle-{args.source}-{label}-"):
                continue
        else:
            config = {
                "job_name": name,
                "jobs_dir": JOBS.as_posix(),
                "n_concurrent_trials": MAX_CONCURRENT,
                "agents": [{"name": "oracle"}],
                "verifier": {**suite.verifier(args.source), "disable": label == "unverified"},
                **merge_targets(group),
            }
            print(f"{name}: {len(group)} tasks, -n {MAX_CONCURRENT}", flush=True)
            harbor_io.run_job(config, JOBS / f"{name}.json")
            job_dir = JOBS / name
        print(f"{job_dir.name}:")
        status |= print_oracle(job_dir, group, verified=label == "verified")
    return status


def by_task_name(job_dir: Path) -> dict[str, dict]:
    """Each trial's result.json by bare task name (Harbor truncates trial dir names)."""
    out = {}
    for trial in harbor_io.trial_dirs(job_dir):
        result = harbor_io.read_json(trial / "result.json") or {}
        out[str(result.get("task_name", "")).split("/")[-1]] = result | {"trial_dir": trial.as_posix()}
    return out


def print_oracle(job_dir: Path, tasks: list[Task], *, verified: bool) -> int:
    by_task = by_task_name(job_dir)
    failed = 0
    for task in tasks:
        result = by_task.get(task.name)
        image = harbor_io.task_image(task)
        size = harbor_io.image_size_mb(image) if image else None
        if result is None:
            outcome, wall = "MISSING", None
        else:
            error = harbor_io.exception_info(result).get("exception_type")
            reward = ((result.get("verifier_result") or {}).get("rewards") or {}).get("reward")
            failed_steps = [step["step_name"] for step in harbor_io.steps(result)
                            if ((step.get("verifier_result") or {}).get("rewards") or {}).get("reward") != 1]
            if error:
                outcome = f"FAIL {error}"
            elif verified:
                outcome = "PASS" if reward == 1 else f"FAIL reward={reward}" + (
                    f" ({', '.join(failed_steps)})" if failed_steps else "")
            else:
                outcome = "RAN (verification off)"
            wall = harbor_io.seconds(result.get("started_at"), result.get("finished_at"))
        failed += not outcome.startswith(("PASS", "RAN"))
        wall_text = "-" if wall is None else f"{round(wall)}s"
        size_text = "-" if size is None else size
        print(f"  {task.name:45} {outcome:24} wall {wall_text}  image {size_text} MB compressed  {image or '-'}")
    return 1 if failed else 0


def dry_cmd(args: argparse.Namespace) -> int:
    import dry

    try:
        specs = checked(named(pack.WORKTREE, args.baseline))
    except ValueError as error:
        print(f"refusing: {error}")
        return 1
    keys = list(dict.fromkeys(args.tasks or [key for key in DRY_TASKS if suite.candidates(key.partition(":")[0])]))
    tasks = [replace(find_task(key), tool_schemas=args.tool_schemas) for key in keys]
    judge_task = find_task(args.judge_task) if args.judge_task else None
    if unfetched([*tasks, *([judge_task] if judge_task else [])]):
        return 1
    root = JOBS / f"dry-{stamp()}"
    planned = plan_arms(root, specs)
    print(f"AutomationBench tool schemas: {args.tool_schemas}")
    for arm, info in planned.items():
        print(arm_line(arm, info))
    outcomes = dry.run(tasks, planned, extension.load(PACKAGE).extension, args.model, root, judge_task,
                       judge_model=args.judge_model, concurrent=args.n)
    failed = 0
    for outcome in outcomes:
        failed += bool(outcome.failures)
        print(f"{'FAIL' if outcome.failures else 'PASS'} {outcome.name}")
        print(f"  job {outcome.job_dir.relative_to(BENCH)}  capture {outcome.capture.relative_to(BENCH)}")
        for line in outcome.failures:
            print(f"  ! {line}")
        for line in outcome.notes:
            print(f"  - {line[:400]}")
    print("first request, system prompt plus tools JSON, in chars (not tokens):")
    for task in tasks:
        size = {outcome.arm: outcome.prompt_chars for outcome in outcomes if outcome.task == task}
        print("  " + prompt_size_line(task.key, {arm: (spec, size.get(arm)) for arm, spec in specs.items()}))
    return 1 if failed else 0


def prompt_size_line(key: str, sizes: dict[str, tuple[str, int | None]]) -> str:
    """Each arm's spec and first-request size, then the candidate's size less each baseline's."""
    candidate = sizes[CANDIDATE][1]
    shown = [f"{arm} {spec} {'-' if chars is None else f'{chars:,}'} chars" for arm, (spec, chars) in sizes.items()]
    differences = [f"{CANDIDATE} - {arm} " + ("-" if chars is None or candidate is None else f"{candidate - chars:+,}")
                   + " chars" for arm, (_, chars) in sizes.items() if arm != CANDIDATE]
    return f"{key}: " + ", ".join(shown + differences)


def arm_line(arm: str, info: dict) -> str:
    return f"{arm}: {describe(info)}" + (f" package {info['sha256'][:16]}" if "sha256" in info else "")


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def checked(specs: dict[str, str]) -> dict[str, str]:
    """The specs, once each git ref is known to name a commit, so nothing is created for a typo."""
    for spec in specs.values():
        if preset(spec) is None:
            pack.resolve(spec)
    return specs


def diff_stat(package: pack.Package) -> str:
    """What the worktree's pack changes from HEAD's, over the files npm ships."""
    files = json.loads(pack.git("show", f"{package.tree}:package.json"))["files"]
    diff = pack.git("diff", "--stat", pack.package_tree(package.commit, PACKAGE), package.tree, "--",
                    "package.json", *files).decode().strip()
    return diff or "(no uncommitted changes to the package)"


def plan_arms(exp: Path, specs: dict[str, str]) -> dict[str, dict]:
    """plan["arms"]: a stock arm's preset, settings and exposure, or the package an extension arm's ref packs to."""
    out = {}
    for arm, spec in specs.items():
        if (name := preset(spec)) is not None:
            out[arm] = {"pi": name, **asdict(PRESETS[name])}
            continue
        package = pack.pack(spec, exp / "packages", PACKAGE)
        out[arm] = {"extension": PACKAGE, "ref": spec, "commit": package.commit, "tree": package.tree,
                    "package": package.path.as_posix(), "sha256": package.sha256}
        if spec == pack.WORKTREE:
            out[arm]["diff_stat"] = diff_stat(package)
    return out


def token_file(args: argparse.Namespace) -> Path:
    from pi_agent import TokenError, read_token, token_path

    path = Path(args.token_file).expanduser() if args.token_file else token_path()
    try:
        read_token(path)
    except TokenError as error:
        raise SystemExit(str(error)) from None
    return path.resolve()


def estimate(runs_by_source: dict[str, int], concurrent: int) -> str:
    minutes = sum(EST_WALL_MIN_PER_RUN[source] * n for source, n in runs_by_source.items()) / concurrent
    return f"about {minutes / 60:.1f} h at -n {concurrent} (rough: " + ", ".join(
        f"{n} {source} x ~{EST_WALL_MIN_PER_RUN[source]} min" for source, n in runs_by_source.items()) + ")"


def start(exp: Path, plan: dict) -> int:
    import supervisor

    (exp / "plan.json").write_text(json.dumps(plan, indent=2), encoding="utf-8")
    pid = supervisor.launch_detached(exp)
    if pid is None:
        print("could not start the supervisor in the background")
        return 1
    print(f"started the supervisor (pid {pid}); log {(exp / 'supervisor.log').relative_to(BENCH)}")
    print(f"  status: uv run --project bench python bench/cli.py status {exp.name}")
    print(f"  resume: uv run --project bench python bench/cli.py resume {exp.name}")
    print(f"  stop:   uv run --project bench python bench/cli.py stop {exp.name}")
    return 0


def new_experiment(name: str) -> Path:
    exp = RUNS / name
    if (exp / "plan.json").is_file():
        raise SystemExit(f"{name}: already launched; `resume {name}` continues it")
    exp.mkdir(parents=True, exist_ok=True)
    return exp


def confirm(runs: list[dict], concurrent: int, yes: bool) -> bool:
    counts = Counter(run["source"] for run in runs)
    print(f"{len(runs)} runs: " + ", ".join(f"{n} {source}" for source, n in counts.items()))
    print(f"duration: {estimate(counts, concurrent)}")
    if not yes:
        print("Nothing started. Add --yes to launch.")
    return yes


def calibrate(args: argparse.Namespace) -> int:
    if args.tasks:
        tasks = [find_task(key) for key in dict.fromkeys(args.tasks)]
    else:
        tasks = []
        defaults = [source for source in suite.SOURCES if suite.pinned_split(source) is None]
        for source in dict.fromkeys(args.sources or defaults):
            found = suite.candidates(source)
            print(f"{source}: {len(found)} candidates" + ("" if found else " (none yet; skipped)"))
            tasks += found
    if unfetched(tasks):
        return 1
    try:
        checked({"baseline": args.baseline})
    except ValueError as error:
        print(f"refusing: {error}")
        return 1
    runs = [{"key": {"task": t.key, "arm": "baseline", "rep": rep, "model": args.model},
             "source": t.source, "name": t.name, "split": None}
            for rep in range(1, args.reps + 1) for t in tasks]
    if not confirm(runs, args.n, args.yes):
        return 0
    path = token_file(args)
    exp = new_experiment(args.name or f"calibrate-{args.model.removeprefix('claude-')}-{stamp()}")
    plan = {"name": exp.name, "kind": "calibrate", "created": stamp(), "model": args.model,
            "judge_model": args.judge_model, "arms": plan_arms(exp, {"baseline": args.baseline}),
            "runs": runs, "max_concurrent": args.n, "token_file": path.as_posix()}
    if args.endpoint:
        plan["endpoint"] = args.endpoint
    return start(exp, plan)


def arm_order(arms: list[str], index: int, rep: int) -> list[str]:
    """The arms rotated so each goes first equally often, over consecutive tasks and over reps."""
    start = (index + rep) % len(arms)
    return arms[start:] + arms[:start]


def pick(tasks: list[dict], split: str, sources: list[str] | None) -> list[dict]:
    """The frozen tasks of one split, of the given sources only when some are given."""
    return [entry for entry in tasks if entry["split"] == split and (not sources or entry["source"] in sources)]


def ab(args: argparse.Namespace) -> int:
    try:
        specs = checked(named(args.candidate, args.baseline))
    except ValueError as error:
        print(f"refusing: {error}")
        return 1
    frozen = harbor_io.read_json(args.frozen)
    if not frozen:
        print(f"no {args.frozen}; run `freeze` on a calibration, or `pin`, first")
        return 1
    prereg = Path(args.prereg)
    if not prereg.is_file():
        print(f"{prereg}: no pre-registration. Fill in bench/preregistration.md first, as a copy.")
        return 1
    picked = pick(frozen["tasks"], args.split, args.sources)
    if not picked:
        print(f"no {args.split} tasks" + (f" from {', '.join(args.sources)}" if args.sources else "")
              + f" in {args.frozen}")
        return 1
    # Only a source built both ways has tool schemas to choose, and the plain build is checked against the upstream one.
    variant = ({"tool_schemas": args.tool_schemas} if any(entry["source"] in suite.PLAIN_TASKS for entry in picked)
               else {})
    if args.tool_schemas == PLAIN and not variant:
        print("refusing: --tool-schemas plain, and no picked task has a plain build")
        return 1
    if unfetched([Task(entry["source"], entry["task"], tool_schemas=build) for entry in picked
                  for build in dict.fromkeys((UPSTREAM, args.tool_schemas))]):
        return 1
    drift = []
    for entry in picked:
        task = Task(entry["source"], entry["task"])
        digest = harbor_io.task_digest(task, entry["task_digest"])
        image = harbor_io.image_digest(entry["image"]) if entry["image"] else None
        if digest != entry["task_digest"]:
            drift.append(f"{entry['task']}: task {digest} != frozen {entry['task_digest']}")
        if image != entry["image_digest"]:
            drift.append(f"{entry['task']}: image {entry['image']} now {image}, frozen {entry['image_digest']}")
        if args.tool_schemas == PLAIN:
            # The plain build has no frozen digest: it is the frozen task requiring only the parameters with no default.
            drift += suite.plain_drift(task)
    if drift:
        print(f"refusing: tasks changed since {args.frozen} pinned them\n  " + "\n  ".join(drift))
        return 1
    order = [CANDIDATE, *(arm for arm in specs if arm != CANDIDATE)]
    runs = []
    for rep in range(1, args.reps + 1):
        for index, entry in enumerate(picked):
            runs += [{"key": {"task": f"{entry['source']}:{entry['task']}", "arm": arm, "rep": rep,
                              "model": args.model}, "source": entry["source"], "name": entry["task"],
                      "split": entry["split"]} for arm in arm_order(order, index, rep)]
    print("arms: " + ", ".join(f"{arm} = {spec}" for arm, spec in specs.items()))
    if variant:
        print(f"AutomationBench tool schemas: {args.tool_schemas}")
    if not confirm(runs, args.n, args.yes):
        return 0
    path = token_file(args)
    exp = new_experiment(args.name or f"ab-{args.split}-{args.model.removeprefix('claude-')}-{stamp()}")
    shutil.copyfile(prereg, exp / "preregistration.md")
    plan = {"name": exp.name, "kind": "ab", "created": stamp(), "model": args.model, "judge_model": args.judge_model,
            "split": args.split, "sources": args.sources, **variant, "reps": args.reps,
            "frozen": args.frozen.resolve().as_posix(), "frozen_sha256": sha256_file(args.frozen),
            "prereg_sha256": sha256_file(prereg),
            "arms": plan_arms(exp, specs),
            "runs": runs, "max_concurrent": args.n, "token_file": path.as_posix()}
    if args.endpoint:
        plan["endpoint"] = args.endpoint
    for arm, info in plan["arms"].items():
        print(arm_line(arm, info))
    return start(exp, plan)


def probe_cmd(args: argparse.Namespace) -> int:
    if not NAME.fullmatch(args.name):
        print(f"refusing: {args.name}: a probe name matches [a-z][a-z0-9-]*")
        return 1
    exp = RUNS / f"probe-{args.name}"
    if (exp / "plan.json").is_file():
        if args.arms or args.tasks:
            print(f"{exp.name}: already launched; showing its table. `resume {exp.name}` continues it.")
        return probe_table(exp, args.reference)
    return probe_launch(exp, args)


def probe_table(exp: Path, reference: str | None) -> int:
    import probe
    import report

    plan = json.loads((exp / "plan.json").read_text(encoding="utf-8"))
    name = reference or plan["reference"]
    beside = (name, *probe.experiment_records(probe.find_reference(name, RUNS, RESULTS))) if name else None
    print(probe.table(plan, report.records(exp), beside), end="")
    return 0


def probe_launch(exp: Path, args: argparse.Namespace) -> int:
    import probe

    if not (args.arms and args.tasks and args.model):
        print(f"{exp.name}: not launched yet; give --arms, --tasks and --model")
        return 1
    try:
        specs = probe_named(args.arms)
    except ValueError as error:
        print(f"refusing: {error}")
        return 1
    if args.reference:
        probe.find_reference(args.reference, RUNS, RESULTS)
    tasks = [replace(find_task(key), tool_schemas=args.tool_schemas) for key in dict.fromkeys(args.tasks)]
    variant = {"tool_schemas": args.tool_schemas} if any(task.source in suite.PLAIN_TASKS for task in tasks) else {}
    if unfetched(tasks):
        return 1
    runs = [{"key": {"task": task.key, "arm": arm, "rep": rep, "model": args.model}, "source": task.source,
             "name": task.name, "split": None}
            for rep in range(1, args.reps + 1) for index, task in enumerate(tasks)
            for arm in arm_order(list(specs), index, rep)]
    print(probe.LABEL)
    print("arms: " + ", ".join(f"{arm} = {spec}" for arm, spec in specs.items()))
    if variant:
        print(f"AutomationBench tool schemas: {args.tool_schemas}")
    if not confirm(runs, args.n, args.yes):
        return 0
    path = token_file(args)
    exp = new_experiment(exp.name)
    plan = {"name": exp.name, "kind": "probe", "created": stamp(), "model": args.model,
            "judge_model": args.judge_model, **variant, "reps": args.reps, "reference": args.reference,
            "arms": plan_arms(exp, specs), "runs": runs, "max_concurrent": args.n, "token_file": path.as_posix()}
    if args.endpoint:
        plan["endpoint"] = args.endpoint
    for arm, info in plan["arms"].items():
        print(arm_line(arm, info))
    status = start(exp, plan)
    print(f"  table:  uv run --project bench python bench/cli.py probe {args.name}")
    return status


def experiment(name: str | None) -> Path:
    if name and Path(name).is_dir():
        return Path(name).resolve()
    if name:
        if not (RUNS / name / "plan.json").is_file():
            raise SystemExit(f"{name}: no such experiment under bench/runs")
        return RUNS / name
    dirs = sorted((path for path in RUNS.glob("*") if (path / "plan.json").is_file()),
                  key=lambda p: (p / "plan.json").stat().st_mtime)
    if not dirs:
        raise SystemExit("no experiments under bench/runs")
    return dirs[-1]


def supervise(args: argparse.Namespace) -> int:
    import supervisor

    log = open(args.log, "a", encoding="utf-8", buffering=1)
    sys.stdout = sys.stderr = log
    return supervisor.Supervisor(experiment(args.exp)).run()


def status_cmd(args: argparse.Namespace) -> int:
    import supervisor

    print(supervisor.status(experiment(args.exp)))
    return 0


def resume(args: argparse.Namespace) -> int:
    import supervisor

    exp = experiment(args.exp)
    if supervisor.is_running(exp):
        print(f"{exp.name}: the supervisor is already running")
        return 0
    state = supervisor.read(exp / "state.json")
    state.pop("halted", None)
    if args.now:
        state.pop("paused_until", None)
    if state:
        supervisor.write(exp / "state.json", state)
    pid = supervisor.launch_detached(exp)
    print(f"{exp.name}: supervisor started (pid {pid})" if pid else "could not start the supervisor")
    return 0 if pid else 1


def stop(args: argparse.Namespace) -> int:
    exp = experiment(args.exp)
    (exp / "STOP").touch()
    print(f"{exp.name}: asked the supervisor to stop; running attempts end now and rerun on resume")
    return 0


def report_cmd(args: argparse.Namespace) -> int:
    import report

    exp = experiment(args.exp)
    plan = json.loads((exp / "plan.json").read_text(encoding="utf-8"))
    recs = report.records(exp)
    text = report.report_md(plan, recs)
    (exp / "runs.jsonl").write_text("".join(json.dumps(r) + "\n" for r in recs), encoding="utf-8")
    (exp / "report.md").write_text(text, encoding="utf-8")
    print(text)
    if lines := report.judge_lines(recs):
        print("judge cost next to agent cost, per ShellBench run:\n" + "\n".join(lines))
    if args.out:
        out = RESULTS / args.out
        out.mkdir(parents=True, exist_ok=True)
        for name in ("runs.jsonl", "report.md", "preregistration.md"):
            if (exp / name).is_file():
                shutil.copyfile(exp / name, out / name)
        print(f"copied to {out.relative_to(BENCH)}")
    return 0


def pinned_digest(task: Task, trial_of: dict[str, str]) -> str | None:
    """A local task's digest hashes its files. A registry task's is the version its calibration run used, or with
    no such run, the version suite.toml's dataset ref holds."""
    if task.local_dir is not None:
        return harbor_io.task_digest(task)
    trial = trial_of.get(task.name)
    return (trial and harbor_io.trial_task_digest(BENCH / trial)) or harbor_io.registry_task_digest(task)


def pinned(entries: list[dict], trial_of: dict[str, str]) -> tuple[list[dict], list[str]]:
    """Each entry with its task's digest, image and image digest; and a line for each that could not be pinned. A task
    whose files name no image has none to pin; one whose files are not here has an image no one can read."""
    out, unpinned = [], []
    for entry in entries:
        task = Task(entry["source"], entry["task"])
        digest = pinned_digest(task, trial_of)
        image = harbor_io.task_image(task, digest)
        image_digest = harbor_io.image_digest(image) if image else None
        unknown = image is None and harbor_io.task_dir(task, digest) is None
        if digest is None or unknown or (image and image_digest is None):
            unpinned.append(f"{entry['task']}: task digest {digest}, image {image} digest {image_digest}")
        out.append({**entry, "task_digest": digest, "image": image, "image_digest": image_digest})
    return out, unpinned


def freeze_cmd(args: argparse.Namespace) -> int:
    import report

    exps = [experiment(name) for name in args.exp] if args.exp else [experiment(None)]
    plans = [json.loads((exp / "plan.json").read_text(encoding="utf-8")) for exp in exps]
    if not_calibrations := [plan["name"] for plan in plans if plan["kind"] != "calibrate"]:
        print(f"not calibrations: {', '.join(not_calibrations)}")
        return 1
    config = suite.load()
    calibrated = {run["source"] for plan in plans for run in plan["runs"]}
    picked = suite.selections(config)
    sources = [source for source in suite.SOURCES if source in (args.sources or calibrated) and source in picked]
    selections = {source: selection for source, selection in picked.items() if source in sources}
    by_peak = {source for source in sources if selections[source].by_peak}
    if others := [plan["name"] for plan in plans if plan["arms"]["baseline"].get("pi") != "default"
                  and any(run["source"] in by_peak for run in plan["runs"])]:
        print(f"refusing: {', '.join(sorted(by_peak))} freeze from pi:default calibrations only, "
              f"and these ran another baseline: {', '.join(others)}")
        return 1
    published_pass_rates = {task.name: task.published_pass_rate
                            for source in suite.SOURCES for task in suite.candidates(source, config)}
    recs = [r for exp in exps for r in report.records(exp) if r["task"] in published_pass_rates]
    chosen, problems = report.freeze(recs, published_pass_rates, selections)
    if lines := report.judge_lines(recs):
        print("judge cost next to agent cost, per ShellBench run:\n" + "\n".join(lines))
    if problems:
        print("cannot freeze; too few eligible tasks:\n  " + "\n  ".join(problems))
        return 1
    trial_of = {r["task"]: r.get("trial_dir") for r in recs if r.get("trial_dir")}
    tasks, unpinned = pinned(chosen, trial_of)
    if unpinned:
        print("cannot freeze; could not pin these tasks (is Docker running and the registry reachable?):\n  "
              + "\n  ".join(unpinned))
        return 1
    created = stamp()
    freezes = {source: {"created": created, "calibrations": [plan["name"] for plan in plans],
                        "model": plans[0]["model"], "rule": report.freeze_rule(source, selection),
                        "seed": report.FREEZE_SEED}
               for source, selection in selections.items()}
    frozen = report.merge_frozen(harbor_io.read_json(FROZEN), freezes, tasks)
    FROZEN.write_text(json.dumps(frozen, indent=2) + "\n", encoding="utf-8")
    for entry in tasks:
        measure = (f"median peak prompt {entry['median_peak_prompt_tokens']:,.0f}"
                   if "median_peak_prompt_tokens" in entry else f"solve rate {entry['solve_rate']:.2f}")
        print(f"  {entry['split']:8} {entry['source']:22} {entry['task']}  {measure}")
    kept = len(frozen["tasks"]) - len(tasks)
    print(f"wrote {FROZEN.relative_to(BENCH)}: {len(tasks)} tasks from {', '.join(sources)}; "
          f"{kept} of other sources kept as they were")
    return 0


def pin_cmd(args: argparse.Namespace) -> int:
    return pin_source(args.source, args.out or FROZEN) if args.source else pin_confirm(args.out or BENCH / "confirm.json")


def pin_source(source: str, out: Path) -> int:
    """Every candidate of a source that takes no calibration, in its split, into frozen.json with its digests."""
    import report

    config = suite.load()
    split = suite.pinned_split(source, config)
    candidates = suite.candidates(source, config)
    if unfetched(candidates):
        return 1
    tasks, unpinned = pinned([{"task": task.name, "source": task.source, "split": split} for task in candidates], {})
    if unpinned:
        print("cannot pin:\n  " + "\n  ".join(unpinned))
        return 1
    record = {"created": stamp(), "rule": f"every candidate in suite.toml, in the {split} split; no calibration"}
    frozen = report.merge_frozen(harbor_io.read_json(out), {source: record}, tasks)
    out.write_text(json.dumps(frozen, indent=2) + "\n", encoding="utf-8")
    for entry in tasks:
        print(f"  {entry['split']:8} {entry['source']:22} {entry['task']}  {entry['task_digest']}")
    print(f"wrote {out.name}: {len(tasks)} {source} tasks; other sources kept as they were")
    return 0


def pin_confirm(out: Path) -> int:
    """Every source's confirm tasks, pinned as frozen.json pins its tasks."""
    config = suite.load()
    chosen = {source: suite.confirm(source, config) for source in suite.SOURCES}
    if unfetched([task for tasks in chosen.values() for task in tasks]):
        return 1
    entries = [{"task": task.name, "source": task.source, "prior": None, "split": "confirm", "solve_rate": None}
               for tasks in chosen.values() for task in tasks]
    tasks, unpinned = pinned(entries, {})
    if unpinned:
        print("cannot pin; a registry task needs an oracle run to download it, and an image needs Docker and the "
              "registry:\n  " + "\n  ".join(unpinned))
        return 1
    rule = "; ".join(f"{source}: {config['sources'][source]['confirm_rule']}" for source, found in chosen.items()
                     if found)
    pinned_file = {"created": stamp(), "rule": rule, "seed": config["sources"]["swe-rebench"]["seed"], "tasks": tasks}
    out.write_text(json.dumps(pinned_file, indent=2) + "\n", encoding="utf-8")
    for entry in tasks:
        print(f"  {entry['source']:16} {entry['task']}")
    print(f"wrote {out}: {len(tasks)} tasks")
    return 0


def rejudge_cmd(args: argparse.Namespace) -> int:
    import rejudge

    rows = rejudge.rejudge(experiment(args.exp), args.n, args.judge_model)
    print(rejudge.summarize(rows))
    return 1 if any(row.get("error") for row in rows) else 0


def chain_cmd(args: argparse.Namespace) -> int:
    import chain

    directory = chain.chain_dir(args.name)
    if args.status:
        if not (directory / "chain.json").is_file():
            print(f"{args.name}: no chain")
            return 1
        print(chain.status(args.name))
        return 0
    if args.steps:
        steps = json.loads(Path(args.steps).read_text(encoding="utf-8"))
        if problems := chain.problems(args.name, steps, parser().parse_args):
            print("refusing:\n  " + "\n  ".join(problems))
            return 1
        try:
            chain.create(args.name, steps)
        except chain.Refused as refusal:
            print(f"refusing: {refusal}")
            return 1
    elif not (directory / "chain.json").is_file():
        print(f"{args.name}: no chain; create it with --steps <file>")
        return 1
    if chain.driver_running(directory):
        print(f"{args.name}: the driver is already running")
        return 0
    pid = chain.launch(args.name)
    if pid is None:
        print("could not start the driver in the background")
        return 1
    print(f"started the driver (pid {pid}); log {(directory / 'chain.log').relative_to(BENCH)}")
    print(f"  status: uv run --project bench python bench/cli.py chain {args.name} --status")
    return 0


def drive(args: argparse.Namespace) -> int:
    import chain

    log = open(args.log, "a", encoding="utf-8", buffering=1)
    sys.stdout = sys.stderr = log
    return chain.drive(Path(args.dir), main)


def tool_schemas_arg(command: argparse.ArgumentParser) -> None:
    command.add_argument("--tool-schemas", choices=(UPSTREAM, PLAIN), default=UPSTREAM,
                         help="AutomationBench's: upstream marks every parameter required, plain only those with no "
                              "default")


def parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="cli.py", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)

    command = commands.add_parser("fetch", help="build the ShellBench and AutomationBench task dirs")
    command.set_defaults(run=fetch)

    command = commands.add_parser("oracle", help="oracle job over one source's candidates; no model calls")
    command.add_argument("source", choices=suite.SOURCES)
    command.add_argument("--pool", choices=POOLS, default="candidates", help="candidates, or the confirm tasks")
    command.add_argument("--only", nargs="*", help="limit to these task names")
    command.add_argument("--show", help="print an earlier oracle job instead of running one")
    command.set_defaults(run=oracle)

    command = commands.add_parser("dry", help="every arm against a local stub with a fake token; no model calls")
    command.add_argument("--baseline", required=True, nargs="+",
                         help="git ref or pi:<preset>; name each of several as name=spec")
    command.add_argument("--model", default="claude-sonnet-5-5", choices=MODELS)
    command.add_argument("--judge-model", default="claude-sonnet-5-5", choices=JUDGE_MODELS)
    command.add_argument("--tasks", nargs="*", help="source:name keys; default one task per source with candidates")
    command.add_argument("--judge-task", default="shellbench:79115d-make-text-note")
    command.add_argument("-n", type=int, default=MAX_CONCURRENT, choices=range(1, MAX_CONCURRENT + 1),
                         help="arm runs at once")
    tool_schemas_arg(command)
    command.set_defaults(run=dry_cmd)

    def experiment_args(command: argparse.ArgumentParser, *, model_required: bool = True, named: bool = True) -> None:
        command.add_argument("--model", required=model_required, choices=MODELS)
        command.add_argument("--judge-model", default="claude-sonnet-5-5", choices=JUDGE_MODELS,
                             help="the ShellBench judge, as preregistration.md fixes it")
        command.add_argument("-n", type=int, default=MAX_CONCURRENT, choices=range(1, MAX_CONCURRENT + 1))
        if named:
            command.add_argument("--name", help="experiment dir name under bench/runs")
        command.add_argument("--token-file", help=f"default: ${TOKEN_FILE_ENV} or {DEFAULT_TOKEN_FILE.as_posix()}")
        command.add_argument("--endpoint", help=argparse.SUPPRESS)
        command.add_argument("--yes", action="store_true", help="launch; without it, only print the plan")

    command = commands.add_parser("calibrate", help="baseline arm once per candidate, in the background")
    command.add_argument("--baseline", required=True, help="git ref or pi:<preset>; a freeze by peak prompt takes "
                                                           "pi:default only")
    command.add_argument("--sources", nargs="*", choices=suite.SOURCES)
    command.add_argument("--tasks", nargs="*", help="source:name keys instead of every candidate")
    command.add_argument("--reps", type=int, default=1)
    experiment_args(command)
    command.set_defaults(run=calibrate)

    calibrated = [source for source in suite.SOURCES if suite.pinned_split(source) is None]
    command = commands.add_parser("freeze", help="pick each source's quota from calibrations into bench/frozen.json")
    command.add_argument("exp", nargs="*", help="calibration names; default the newest")
    command.add_argument("--sources", nargs="*", choices=calibrated,
                         help="default: the sources the calibrations ran; frozen.json keeps every other source's tasks")
    command.set_defaults(run=freeze_cmd)

    command = commands.add_parser("pin", help="every source's confirm tasks into bench/confirm.json; or, given a "
                                              "source that takes no calibration, its candidates into bench/frozen.json")
    command.add_argument("source", nargs="?", choices=[source for source in suite.SOURCES if source not in calibrated])
    command.add_argument("--out", type=Path, help="default: bench/confirm.json, or bench/frozen.json for a source")
    command.set_defaults(run=pin_cmd)

    command = commands.add_parser("ab", help="baseline arms against a candidate arm, in the background")
    command.add_argument("--baseline", required=True, nargs="+",
                         help="git ref or pi:<preset>; name each of several as name=spec")
    command.add_argument("--candidate", default=pack.WORKTREE, help="git ref or pi:<preset>; default the working tree")
    command.add_argument("--split", required=True, choices=suite.SPLITS)
    command.add_argument("--sources", nargs="*", choices=suite.SOURCES, help="only these sources' tasks; default all")
    command.add_argument("--reps", type=int, default=3)
    command.add_argument("--prereg", required=True, help="the filled-in pre-registration")
    tool_schemas_arg(command)
    command.add_argument("--frozen", type=Path, default=FROZEN, help="the pinned tasks; default bench/frozen.json")
    experiment_args(command)
    command.set_defaults(run=ab)

    command = commands.add_parser("probe", help="exploratory: a few tasks, any arms, in the background; run it "
                                                "again for each task's table beside a reference experiment's")
    command.add_argument("name", help="the experiment is bench/runs/probe-<name>")
    command.add_argument("--arms", nargs="+", help="git ref or pi:<preset>, each optionally as name=spec")
    command.add_argument("--tasks", nargs="+", help="source:name keys, candidates or confirm tasks")
    command.add_argument("--reps", type=int, default=1)
    command.add_argument("--reference", help="experiment beside whose runs of the same tasks the table shows the "
                                             "probe's: a name under bench/runs or bench/results, or a path")
    experiment_args(command, model_required=False, named=False)
    tool_schemas_arg(command)
    command.set_defaults(run=probe_cmd)

    for name, run, help_text in (("status", status_cmd, "done, errored and remaining runs; pause state"),
                                 ("resume", resume, "start the supervisor again; safe to repeat"),
                                 ("stop", stop, "stop the supervisor and its running attempts")):
        command = commands.add_parser(name, help=help_text)
        command.add_argument("exp", nargs="?", help="experiment name; default the newest")
        if name == "resume":
            command.add_argument("--now", action="store_true", help="drop a limit pause instead of waiting it out")
        command.set_defaults(run=run)

    command = commands.add_parser("chain", help="cli.py steps run one after another in the background, "
                                                "through limit pauses; safe to start again")
    command.add_argument("name", help="the chain's dir name under bench/runs")
    command.add_argument("--steps", help='JSON file: [{"argv": [cli args], "exp": experiment name or null}]')
    command.add_argument("--status", action="store_true", help="each step's state; experiments' run counts")
    command.set_defaults(run=chain_cmd)

    command = commands.add_parser("report", help="runs.jsonl and report.md for an experiment")
    command.add_argument("exp", nargs="?")
    command.add_argument("--out", help="also copy the committed files to bench/results/<out>")
    command.set_defaults(run=report_cmd)

    command = commands.add_parser("rejudge", help="judge saved ShellBench inputs again; reports the flip rate")
    command.add_argument("exp", nargs="?")
    command.add_argument("-n", type=int, default=10, help="how many judged runs, in task order")
    command.add_argument("--judge-model", choices=JUDGE_MODELS, help="default: the experiment's judge")
    command.set_defaults(run=rejudge_cmd)

    command = commands.add_parser("supervise")
    command.add_argument("exp")
    command.add_argument("--log", required=True)
    command.set_defaults(run=supervise)

    command = commands.add_parser("drive")
    command.add_argument("dir")
    command.add_argument("--log", required=True)
    command.set_defaults(run=drive)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    return args.run(args)


if __name__ == "__main__":
    sys.exit(main())
