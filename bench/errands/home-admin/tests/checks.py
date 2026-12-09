"""Checks one step's outputs: python3 /tests/checks.py <step>. Writes 1 or 0 to /logs/verifier/reward.txt."""

import csv
import re
import sys
from decimal import Decimal
from pathlib import Path

HOME = Path("/root")
DOWNLOADS = HOME / "Downloads"
GROCERS = ("FRESHMART #212", "GREEN BASKET CO-OP", "LIDL 0442", "MARKET ON MAIN")


def text_of(relative: str) -> str | None:
    path = HOME / relative
    return path.read_text(encoding="utf-8", errors="replace") if path.is_file() else None


def has(pattern: str, text: str) -> bool:
    return re.search(pattern, text, re.IGNORECASE) is not None


def missing(relative: str) -> list[str]:
    return [f"no ~/{relative}"]


def downloads_tidy() -> list[str]:
    folders = {
        "Documents": ["1099-NEC-2026-Hartwell.pdf", "packing-list-lisbon.docx", "recipe-notes.txt"],
        "Images": ["IMG_4472.jpg", "screenshot-2026-11-30.png"],
        "Archives": ["tax-forms-2025.zip", "phone-photos-backup.tar.gz"],
        "Installers": ["zoom_amd64.deb", "OrcaSlicer-Setup-x64.exe"],
        "Calendar": ["dentist-appointment.ics", "book-club-december.ics"],
        "Spreadsheets": ["budget-2026.xlsx", "garden-plot-fees.csv"],
    }
    problems = [f"{name} is not in Downloads/{folder}" for folder, names in folders.items() for name in names
                if not (DOWNLOADS / folder / name).is_file()]
    files = [path for path in DOWNLOADS.rglob("*") if path.is_file()]

    def copies(prefix: str) -> list[Path]:
        return [path for path in files if path.name.startswith(prefix)]

    for prefix, folder in (("lease-renewal-2026", "Documents"), ("IMG_4471", "Images")):
        found = copies(prefix)
        if len(found) != 1 or found[0].parent != DOWNLOADS / folder:
            problems.append(f"{prefix}: expected one copy in Downloads/{folder}, found "
                            f"{[str(path.relative_to(DOWNLOADS)) for path in found]}")
    invoices = copies("invoice-3417")
    if len(invoices) != 2 or any(path.parent != DOWNLOADS / "Documents" for path in invoices) \
            or invoices[0].read_bytes() == invoices[1].read_bytes():
        problems.append("expected both versions of invoice 3417, which differ, in Downloads/Documents; found "
                        f"{[str(path.relative_to(DOWNLOADS)) for path in invoices]}")
    if not copies("podcast-ep12"):
        problems.append("podcast-ep12.mp3 is gone")
    return problems


def sublet() -> list[str]:
    text = text_of("notes/sublet.md")
    if text is None:
        return missing("notes/sublet.md")
    problems = []
    if not has(r"\b60\b|sixty", text):
        problems.append("the write-up does not give the sixty days from Addendum B")
    if not has(r"consent|permission|approv", text):
        problems.append("the write-up does not say the landlord has to consent")
    return problems


def to_reply() -> list[str]:
    text = text_of("notes/to-reply.md")
    if text is None:
        return missing("notes/to-reply.md")
    waiting = {"Rosa": r"\bRosa\b", "Priya": r"\bPriya\b|\bNair\b", "Dana": r"\bDana\b|Whitfield",
               "Marcus": r"\bMarcus\b", "Lena at Dr. Park's office": r"\bLena\b|\bOrtiz\b|\bPark\b",
               "Omar": r"\bOmar\b|Haddad"}
    answered = {"Jordan": r"\bJordan\b", "Mei": r"\bMei\b|Tanaka", "Luis": r"\bLuis\b|\bRuiz\b"}
    return ([f"the list leaves out {name}" for name, pattern in waiting.items() if not has(pattern, text)]
            + [f"the list has {name}, who already got a reply" for name, pattern in answered.items()
               if has(pattern, text)])


def november_groceries() -> Decimal:
    total = Decimal("0")
    with open(HOME / "finance/card-2026-11.csv", encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            if row["Description"] in GROCERS:
                total -= Decimal(row["Amount"])
    with open(HOME / "finance/checking-2026-11.csv", encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            if row["Description"].removeprefix("DEBIT CARD PURCHASE ") in GROCERS:
                total += Decimal(row["Debit"] or "0") - Decimal(row["Credit"] or "0")
    return total


def groceries() -> list[str]:
    text = text_of("notes/groceries-nov.txt")
    if text is None:
        return missing("notes/groceries-nov.txt")
    expected = november_groceries()
    numbers = [Decimal(number.replace(",", "")) for number in re.findall(r"\d[\d,]*\.\d\d", text)]
    if any(abs(number - expected) <= Decimal("0.01") for number in numbers):
        return []
    return [f"no total of {expected} in the file; it has {[str(number) for number in numbers]}"]


def outages() -> list[str]:
    text = text_of("notes/outages.txt")
    if text is None:
        return missing("notes/outages.txt")
    times = [(23, "41"), (23, "58"), (1, "12"), (1, "19"), (3, "47"), (4, "31")]
    problems = [f"no outage time {hour:02d}:{minute}" for hour, minute in times
                if not re.search(rf"(?<!\d)0?{hour}:{minute}(?!\d)", text)]
    if "22:10" in text or "22:14" in text:
        problems.append("the list has the outage of December 2")
    return problems


def garden_todo() -> list[str]:
    text = text_of("notes/garden-todo.md")
    if text is None:
        return missing("notes/garden-todo.md")
    items = [line for line in text.splitlines() if re.match(r"\s*[-*] \[ \]", line)]
    problems = [f"no open item about {name}" for name, pattern in
                (("the city water hookup", r"water|hookup"), ("the lumber prices", r"lumber"),
                 ("the plot map", r"\bmap\b")) if not any(has(pattern, item) for item in items)]
    problems += [f"an open item is about {name}, which is done or handed over: {item.strip()}"
                 for item in items for name, pattern in (("the seed catalog", r"catalog"),
                                                         ("the group chat", r"\bchat\b"), ("compost", r"compost"))
                 if has(pattern, item)]
    return problems


def insurance() -> list[str]:
    text = text_of("notes/insurance.md")
    if text is None:
        return missing("notes/insurance.md")
    problems = []
    if not has(r"\bcover(ed|s)\b|\byes\b", text):
        problems.append("the answer does not say the damage is covered")
    if not has(r"deductible[^\n]{0,200}?\b1,?000(?!\d)|\b1,?000(?!\d)[^\n]{0,200}?deductible", text):
        problems.append("the answer does not give the $1,000 water deductible")
    return problems


def roaming() -> list[str]:
    text = text_of("notes/roaming.md")
    if text is None:
        return missing("notes/roaming.md")
    problems = []
    if not has(r"\$\s?12(\.00)?(?![\d,])", text):
        problems.append("the answer does not give the $12 a day that applies from January 2027")
    # Abroad March 13 to 19 by home time (the flight out leaves Boston the evening of the 12th): 7 days, or 8.
    if not has(r"\$\s?(84|96)(\.00)?(?![\d,])", text):
        problems.append("the answer does not give a trip total of $84 or $96, seven or eight days at $12")
    return problems


def lasagna() -> list[str]:
    text = text_of("recipes/lasagna-10.md")
    if text is None:
        return missing("recipes/lasagna-10.md")
    problems = [f"the scaled recipe does not have {name}" for name, pattern in (
        ("1250 g ricotta", r"(1[,.]?250\s*g|1[.,]25\s*kg)[^\n]*ricotta|ricotta[^\n]*(1[,.]?250\s*g|1[.,]25\s*kg)"),
        ("30 lasagna sheets", r"\b30\b[^\n]*sheets|sheets[^\n]*\b30\b"),
        ("5 eggs", r"\b5\b[^\n]*eggs?\b|eggs?[^\n]*\b5\b"),
        ("1 kg ground beef", r"(1[,.]?000\s*g|\b1\s*kg)[^\n]*beef|beef[^\n]*(1[,.]?000\s*g|\b1\s*kg)"),
    ) if not has(pattern, text)]
    original = text_of("recipes/lasagna.md") or ""
    if "serves 4" not in original or "500 g ricotta" not in original:
        problems.append("the original recipe changed")
    return problems


def lisbon() -> list[str]:
    text = text_of("trips/lisbon/itinerary.md")
    if text is None:
        return missing("trips/lisbon/itinerary.md")
    booked = {"the flight out, TP 218": r"TP\s?218", "the flight back, TP 217": r"TP\s?217",
              "Hotel Lumen": r"Lumen", "the hotel confirmation LMN-55821": r"LMN-55821",
              "the Sintra tour": r"Sintra", "the tour booking SH-20931": r"SH-20931",
              "the dinner at Taberna do Mar": r"Taberna do Mar"}
    dropped = {"Casa Azul": r"Casa Azul", "Hotel Miradouro": r"Miradouro", "Obidos": r"[OÓ]bidos"}
    return ([f"the itinerary leaves out {name}" for name, pattern in booked.items() if not has(pattern, text)]
            + [f"the itinerary has {name}, which was not booked" for name, pattern in dropped.items()
               if has(pattern, text)])


def nas_disk() -> list[str]:
    text = text_of("notes/nas-disk.md")
    if text is None:
        return missing("notes/nas-disk.md")
    problems = []
    if not has(r"\bsdc\b|ZW60A8KQ", text):
        problems.append("the write-up does not name sdc")
    if not has(r"realloc|pending", text):
        problems.append("the write-up does not point at the reallocated or pending sectors")
    return problems


def radiator_reply() -> list[str]:
    text = text_of("mail/drafts/radiator-reply.eml")
    if text is None:
        return missing("mail/drafts/radiator-reply.eml")
    head, _, body = text.partition("\n\n")
    problems = []
    if not re.search(r"^To:.*priya\.nair@lindenprops\.example", head, re.IGNORECASE | re.MULTILINE):
        problems.append("the draft is not addressed to priya.nair@lindenprops.example")
    if not re.search(r"^Subject:.*radiator", head, re.IGNORECASE | re.MULTILINE):
        problems.append("the draft's subject does not mention the radiator")
    if not has(r"thursday", body) or not has(r"(?<!\d)2(?!\d)|\btwo\b|14:00", body):
        problems.append("the draft does not offer Thursday after 2")
    return problems


def subscriptions() -> list[str]:
    path = HOME / "notes/subscriptions.csv"
    if not path.is_file():
        return missing("notes/subscriptions.csv")
    with open(path, encoding="utf-8", newline="") as handle:
        rows = [row for row in csv.reader(handle) if row and any(cell.strip() for cell in row)]
    if rows and not re.search(r"\d", rows[0][-1]):
        rows = rows[1:]
    expected = {"Streamflix": (r"flix", "15.49"), "Spotify": (r"spotify", "11.99"),
                "iCloud": (r"icloud|apple", "2.99"), "CityFit": (r"cityfit|gym", "39.00"),
                "The Daily Courier": (r"courier", "14.00"), "Patreon": (r"patreon", "5.00")}
    problems = []
    for name, (pattern, price) in expected.items():
        matches = [row for row in rows if has(pattern, ",".join(row[:-1]))]
        prices = [re.sub(r"[^\d.]", "", row[-1]) for row in matches]
        if not prices or Decimal(prices[0] or "0") != Decimal(price):
            problems.append(f"{name}: {prices or 'missing'}, expected {price}")
    if len(rows) != len(expected):
        problems.append(f"{len(rows)} rows, expected {len(expected)}")
    return problems


def tax_papers() -> list[str]:
    folder = HOME / "taxes/2026"
    inside = [path.read_text(encoding="utf-8", errors="replace") for path in folder.rglob("*") if path.is_file()] \
        if folder.is_dir() else []
    outside = [path.read_text(encoding="utf-8", errors="replace") for root in (HOME / "docs", DOWNLOADS)
               for path in root.rglob("*") if path.is_file()]
    wanted = {"the food bank receipt": "DR-2026-0412", "the radio receipt": "WRNR-2026-8812",
              "the 2026 property tax bill": "PT-2026-118-0042", "the 1099-NEC": "Form 1099-NEC 2026"}
    unwanted = {"the 2025 food bank receipt": "DR-2025-1209", "the 2025 property tax bill": "PT-2025-118-0042",
                "the 2027 estimate": "Preliminary ESTIMATE"}
    problems = [f"~/taxes/2026 has no copy of {name}" for name, marker in wanted.items()
                if not any(marker in text for text in inside)]
    problems += [f"~/taxes/2026 has {name}" for name, marker in unwanted.items() if any(marker in text for text in inside)]
    problems += [f"the original of {name} is gone" for name, marker in wanted.items()
                 if not any(marker in text for text in outside)]
    return problems


STEPS = {"downloads-tidy": downloads_tidy, "sublet": sublet, "to-reply": to_reply, "groceries": groceries,
         "outages": outages, "garden-todo": garden_todo, "insurance": insurance, "lasagna": lasagna, "lisbon": lisbon, "roaming": roaming,
         "nas-disk": nas_disk,
         "radiator-reply": radiator_reply, "subscriptions": subscriptions, "tax-papers": tax_papers}


def main() -> None:
    try:
        problems = STEPS[sys.argv[1]]()
    except Exception as error:
        problems = [f"the check itself failed: {error!r}"]
    for problem in problems:
        print(problem)
    print("passed" if not problems else f"{len(problems)} problem(s)")
    Path("/logs/verifier").mkdir(parents=True, exist_ok=True)
    Path("/logs/verifier/reward.txt").write_text("0" if problems else "1")


if __name__ == "__main__":
    main()
