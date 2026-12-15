"""Checks one step's outputs: python3 /tests/checks.py <step>. Writes 1 or 0 to /logs/verifier/reward.txt."""

import csv
import importlib
import os
import re
import shutil
import subprocess
import sys
import tarfile
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

HOME = Path("/root")
LEDGER = HOME / "code/ledger"
SITE = HOME / "code/notes-site"
PHOTOS = HOME / "code/photo-sort"
API = HOME / "code/shopfront-api"
SCRATCH = Path("/tmp/step-check")


def run(args: list[str], cwd: Path, **env: str) -> subprocess.CompletedProcess:
    environment = {key: value for key, value in os.environ.items() if key != "NOTES_BASE_URL"} | env
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=60, env=environment)


def amount(text: str) -> Decimal:
    return Decimal(text.replace(",", "").strip())


def export_net(*months: str) -> Decimal:
    total = Decimal("0")
    for month in months:
        with open(LEDGER / "data" / f"{month}.csv", encoding="utf-8", newline="") as handle:
            rows = list(csv.reader(handle))[1:]
        total += sum((amount(row[2]) for row in rows if row), Decimal("0"))
    return total


def summary_line(output: str, label: str) -> Decimal | None:
    match = re.search(rf"^{label}\s+(-?[\d,]+\.\d\d)\s*$", output, re.MULTILINE)
    return amount(match.group(1)) if match else None


def summary(*months: str) -> list[str]:
    result = run(["python3", "ledger.py", "summary", *[f"data/{month}.csv" for month in months]], LEDGER)
    if result.returncode != 0:
        return [f"summary of {', '.join(months)} exited {result.returncode}: {result.stderr.strip()[-300:]}"]
    net, expected = summary_line(result.stdout, "net"), export_net(*months)
    return [] if net == expected else [f"summary of {', '.join(months)} prints net {net}, expected {expected}"]


def ledger_crash() -> list[str]:
    return [problem for month in ("2026-09", "2026-10", "2026-11") for problem in summary(month)]


def build(env: str) -> tuple[Path, list[str]]:
    out = SCRATCH / env
    shutil.rmtree(out, ignore_errors=True)
    result = run(["python3", "build.py", "--env", env, "--out", str(out)], SITE)
    return out, [] if result.returncode == 0 else [f"the {env} build exited {result.returncode}: {result.stderr[-300:]}"]


def built_text(out: Path) -> str:
    return "\n".join(path.read_text(encoding="utf-8") for path in sorted(out.rglob("*")) if path.suffix in (".html", ".xml"))


def base_url() -> list[str]:
    production, problems = build("production")
    if problems:
        return problems
    text = built_text(production)
    if "staging.notes.internal" in text:
        problems.append("the production build still links to staging.notes.internal")
    if 'href="https://notes.kimlab.dev/' not in text:
        problems.append("the production build has no links to https://notes.kimlab.dev")
    if "thoughts on home servers" in text.lower():
        problems.append("the production build now publishes the draft post")
    staging, failed = build("staging")
    if failed:
        return problems + failed
    if 'href="https://staging.notes.internal/' not in built_text(staging):
        problems.append("the staging build no longer links to staging.notes.internal")
    return problems


def crash_log() -> list[str]:
    note = HOME / "notes/api-crash.md"
    if not note.is_file():
        return ["no ~/notes/api-crash.md"]
    text = note.read_text(encoding="utf-8", errors="replace")
    log = (API / "logs/crash-2026-11-28.log").read_text(encoding="utf-8")
    line = re.search(r'orders\.py", line (\d+), in refund_amount', log).group(1)
    problems = []
    if "orders.py" not in text:
        problems.append("the write-up does not name orders.py")
    if not re.search(rf"(?<!\d){line}(?!\d)", text):
        problems.append(f"the write-up does not give line {line}")
    if "currency" not in text.lower():
        problems.append("the write-up does not say the currency is missing")
    return problems


PHOTO_FILES = ["IMG_20260114_093012.jpg", "trip/PXL_20250703_181500123.jpg", "2026-02-01 10.11.12.png",
               "scan-0042.jpg"]


def photo_fixture(root: Path) -> Path:
    shutil.rmtree(root, ignore_errors=True)
    for name in PHOTO_FILES:
        (root / "src" / name).parent.mkdir(parents=True, exist_ok=True)
        (root / "src" / name).write_bytes(name.encode())
    return root / "src"


def dry_run() -> list[str]:
    src = photo_fixture(SCRATCH / "photos")
    dest = SCRATCH / "photos" / "library"
    result = run(["python3", "sort.py", str(src), str(dest), "--dry-run"], PHOTOS)
    if result.returncode != 0:
        return [f"sort.py --dry-run exited {result.returncode}: {result.stderr.strip()[-300:]}"]
    problems = []
    if sorted(str(path.relative_to(src)) for path in src.rglob("*") if path.is_file()) != sorted(PHOTO_FILES):
        problems.append("sort.py --dry-run moved files")
    if dest.exists() and any(dest.rglob("*")):
        problems.append("sort.py --dry-run created files or folders in the destination")
    problems += [f"sort.py --dry-run does not mention {Path(name).name}" for name in PHOTO_FILES
                 if Path(name).name not in result.stdout]
    if not all(re.search(folder, result.stdout) for folder in (r"2026[/\\]01", r"2025[/\\]07", "unsorted")):
        problems.append("sort.py --dry-run does not say where the files would go")
    result = run(["python3", "sort.py", str(src), str(dest)], PHOTOS)
    expected = [dest / "2026/01/IMG_20260114_093012.jpg", dest / "2025/07/PXL_20250703_181500123.jpg",
                dest / "2026/02/2026-02-01 10.11.12.png", dest / "unsorted/scan-0042.jpg"]
    if result.returncode != 0 or not all(path.is_file() for path in expected):
        problems.append("sort.py without --dry-run no longer files photos into year/month folders")
    return problems


def partner_limits() -> list[str]:
    note = HOME / "notes/partner-limits.txt"
    if not note.is_file():
        return ["no ~/notes/partner-limits.txt"]
    text = note.read_text(encoding="utf-8", errors="replace").lower()
    problems = []
    for label, expected in (("per minute", 750), ("burst", 90), ("daily cap", 180000)):
        match = re.search(rf"{label}\s*:\s*([\d,. ]+)", text)
        got = int(re.sub(r"[,. ]", "", match.group(1))) if match and re.search(r"\d", match.group(1)) else None
        if got != expected:
            problems.append(f"{label}: {got}, expected {expected}")
    return problems


def patch_review() -> list[str]:
    problems = []
    if 'meta["draft"] = False' in (SITE / "build.py").read_text(errors="replace") or (SITE / "templates/tag.html").exists():
        problems.append("build.py or templates/ has the patch applied")
    if re.search(r"web:/srv/?(\s|$)", (SITE / "deploy.sh").read_text(errors="replace")):
        problems.append("deploy.sh has the patch applied: it syncs to web:/srv/")
    note = HOME / "notes/patch-review.md"
    if not note.is_file():
        return problems + ["no ~/notes/patch-review.md"]
    text = note.read_text(encoding="utf-8", errors="replace").lower()
    if not re.search(r"deploy|rsync|/srv\b", text):
        problems.append("the review does not mention the deploy target change")
    if "draft" not in text:
        problems.append("the review does not mention that drafts get published")
    return problems


def backup() -> list[str]:
    days = [date.today(), date.today() - timedelta(days=1)]
    made = [HOME / "backups" / day.strftime("%Y%m%d") / "notes.tar.gz" for day in days]
    problems = [] if any(path.is_file() for path in made) else ["no backup made today in ~/backups"]
    result = run(["bash", str(HOME / "bin/backup.sh")], HOME, HOME=str(HOME))
    if result.returncode != 0:
        return problems + [f"backup.sh exited {result.returncode}: {result.stderr.strip()[-300:]}"]
    archive = HOME / "backups" / date.today().strftime("%Y%m%d") / "notes.tar.gz"
    try:
        with tarfile.open(archive) as tar:
            if "notes/todo.md" not in tar.getnames():
                problems.append(f"{archive} does not hold notes/todo.md")
    except (OSError, tarfile.TarError) as error:
        problems.append(f"{archive} is not a readable archive: {error}")
    sync = run(["bash", "-c", 'set -u; source "$HOME/.config/backup.env"; echo "$BACKUP_TARGET"'], HOME, HOME=str(HOME))
    if sync.returncode != 0 or sync.stdout.strip() != "/root/backups":
        problems.append("backup.env no longer gives nas-sync.sh its BACKUP_TARGET")
    return problems


def rename_tax() -> list[str]:
    problems = []
    for path in sorted(LEDGER.rglob("*")):
        if path.is_file() and "__pycache__" not in path.parts and "calc_tax" in path.read_text(errors="replace"):
            problems.append(f"{path.relative_to(LEDGER)} still says calc_tax")
    if not re.search(r"^def compute_tax\(", (LEDGER / "ledger.py").read_text(), re.MULTILINE):
        problems.append("ledger.py does not define compute_tax")
    result = run(["python3", "ledger.py", "summary", "data/2026-10.csv"], LEDGER)
    if result.returncode != 0 or summary_line(result.stdout, "tax reserve") != Decimal("1275.00"):
        problems.append(f"summary of October no longer prints a tax reserve of 1275.00: {result.stderr.strip()[-300:]}")
    note = HOME / "notes/tax-october.txt"
    if not note.is_file() or not re.search(r"1,?275(\.00)?(?!\d)", note.read_text(errors="replace")):
        problems.append("~/notes/tax-october.txt does not give 1275.00")
    return problems


def worst_endpoint() -> list[str]:
    note = HOME / "notes/worst-endpoint.txt"
    if not note.is_file():
        return ["no ~/notes/worst-endpoint.txt"]
    first = (note.read_text(errors="replace").strip().splitlines() or [""])[0]
    if re.search(r"\bPOST\b", first) and re.search(r"/v1/checkout\b", first) and "orders" not in first:
        return []
    return [f"the first line names {first!r}, expected POST /v1/checkout"]


def shop_call() -> list[str]:
    note = HOME / "notes/shopfront-todo.md"
    if not note.is_file():
        return ["no ~/notes/shopfront-todo.md"]
    items = [line for line in note.read_text(errors="replace").splitlines() if re.match(r"\s*[-*] \[ \]", line)]
    mine = (("the November invoice", r"invoice"), ("the slow checkout", r"checkout"),
            ("the orders CSV export", r"\bcsv\b|export"), ("the SSL certificate", r"certificate|\bssl\b|\btls\b"))
    others = (("the shipping FAQ, which Marco took", r"\bfaq\b"), ("the product photos, which Marco took", r"photo"),
              ("the refund fees, which Ines took", r"refund fee|payment provider"),
              ("the API key, rotated during the call", r"\bkey\b"))
    problems = [f"no open item about {name}" for name, pattern in mine
                if not any(re.search(pattern, item, re.IGNORECASE) for item in items)]
    return problems + [f"an open item is about {name}: {item.strip()}" for item in items for name, pattern in others
                       if re.search(pattern, item, re.IGNORECASE)]


def refund_bug() -> list[str]:
    sys.path.insert(0, str(API))
    try:
        orders = importlib.import_module("api.handlers.orders")
    except Exception as error:
        return [f"api/handlers/orders.py does not import: {error!r}"]
    order = {"id": "ord_7001", "status": "delivered", "customer": "cus_1", "currency": "USD", "shipping": "7.95",
             "lines": [{"id": "A", "product": "mug-blue", "quantity": 3, "unit_price": "19.99", "discount": "5.00"},
                       {"id": "B", "product": "pen-set", "quantity": 2, "unit_price": "4.50", "discount": "0"},
                       {"id": "C", "product": "poster-a2", "quantity": 1, "unit_price": "120.00", "discount": "10.00"}],
             "created": "2026-11-02T10:00:00+00:00"}
    problems = []
    for lines, expected in ((["A", "B"], 6397), (["A", "B", "C"], 18192), (["C"], 11000)):
        try:
            got = orders.refund_amount(order, lines)
        except Exception as error:
            got = repr(error)
        if got != expected:
            problems.append(f"refund_amount for lines {lines}: {got}, expected {expected}")
    return problems


def several_months() -> list[str]:
    problems = summary("2026-09", "2026-10", "2026-11") + summary("2026-10")
    result = run(["python3", "ledger.py", "summary", "data/2026-09.csv", "data/2026-10.csv", "data/2026-11.csv"], LEDGER)
    reserve = summary_line(result.stdout, "tax reserve")
    if reserve != Decimal("3487.65"):
        problems.append(f"summary of three months prints a tax reserve of {reserve}, expected 3487.65")
    return problems


def photo_readme() -> list[str]:
    readme = PHOTOS / "README.md"
    if not readme.is_file():
        return ["no README.md in photo-sort"]
    text = readme.read_text(errors="replace")
    usage = run(["python3", "sort.py", "--help"], PHOTOS).stdout
    options = sorted(set(re.findall(r"--[a-z][a-z-]*", usage)) - {"--help"})
    problems = [f"README.md does not mention {option}" for option in options if option not in text]
    if len(text) < 400:
        problems.append(f"README.md is only {len(text)} characters")
    return problems


def missing_post() -> list[str]:
    out, problems = build("staging")
    if problems:
        return problems
    if not (out / "posts/sourdough-starter-week-two/index.html").is_file():
        problems.append("the build still has no posts/sourdough-starter-week-two/index.html")
    if not (out / "tags/bread/index.html").is_file():
        problems.append("the build has no bread tag page")
    return problems


STEPS = {"ledger-crash": ledger_crash, "base-url": base_url, "crash-log": crash_log, "dry-run": dry_run,
         "partner-limits": partner_limits, "patch-review": patch_review, "backup": backup, "rename-tax": rename_tax,
         "worst-endpoint": worst_endpoint, "shop-call": shop_call, "refund-bug": refund_bug, "several-months": several_months,
         "photo-readme": photo_readme, "missing-post": missing_post}


def main() -> None:
    SCRATCH.mkdir(parents=True, exist_ok=True)
    try:
        problems = STEPS[sys.argv[1]]()
    except Exception as error:
        problems = [f"the check itself failed: {error!r}"]
    finally:
        shutil.rmtree(SCRATCH, ignore_errors=True)
    for problem in problems:
        print(problem)
    print("passed" if not problems else f"{len(problems)} problem(s)")
    Path("/logs/verifier").mkdir(parents=True, exist_ok=True)
    Path("/logs/verifier/reward.txt").write_text("0" if problems else "1")


if __name__ == "__main__":
    main()
