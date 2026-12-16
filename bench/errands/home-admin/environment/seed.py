"""Writes one person's home directory: downloads, mail, a lease, bank exports, router and disk logs, notes.

    python3 seed.py <home>

Everything comes from fixed text and one seeded generator, so two runs write the same bytes.
"""

import random
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

HOME = Path(sys.argv[1])
RNG = random.Random(20261210)
ME = "Sam Okafor <sam.okafor@mailbox.example>"


def write(relative: str, text: str | bytes) -> None:
    path = HOME / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(text, bytes):
        path.write_bytes(text)
    else:
        path.write_text(text, encoding="utf-8", newline="\n")


def paragraphs(sentences: list[str], count: int, size: tuple[int, int] = (2, 4)) -> str:
    return "\n\n".join(" ".join(RNG.sample(sentences, RNG.randint(*size))) for _ in range(count))


# ~/Downloads: a mix to sort. Two "(1)" copies are the same file; the invoice's is a corrected one.

def fake_pdf(title: str, *lines: str) -> bytes:
    body = "\n".join(lines)
    return f"%PDF-1.4\n% {title}\n{body}\n%%EOF\n".encode()


def seed_downloads() -> None:
    lease = fake_pdf("Lease renewal 2026", "Linden Court Properties", "Renewal offer for unit 4B, 12 months from "
                     "2026-09-01", "Monthly rent: $1,640.00")
    photo = bytes(RNG.randrange(256) for _ in range(2048))
    files = {
        "invoice-3417.pdf": fake_pdf("Invoice 3417", "Hartwell Design Studio", "Invoice 3417, 2026-10-31",
                                     "Illustration work, October: $1,200.00"),
        "invoice-3417 (1).pdf": fake_pdf("Invoice 3417 (corrected)", "Hartwell Design Studio",
                                         "Invoice 3417, 2026-10-31, corrected 2026-11-04",
                                         "Illustration work, October: $1,350.00"),
        "lease-renewal-2026.pdf": lease,
        "lease-renewal-2026 (1).pdf": lease,
        "1099-NEC-2026-Hartwell.pdf": fake_pdf("Form 1099-NEC 2026", "Payer: Hartwell Design Studio LLC",
                                               "Recipient: Sam Okafor", "Tax year 2026",
                                               "Box 1 nonemployee compensation: $9,850.00"),
        "packing-list-lisbon.docx": b"PK\x03\x04" + b"packing list: adapters, rain jacket, walking shoes\n",
        "recipe-notes.txt": "Ottolenghi-ish lentils: more lemon, less cumin. Double the herbs.\n".encode(),
        "IMG_4471.jpg": photo,
        "IMG_4471 (1).jpg": photo,
        "IMG_4472.jpg": bytes(RNG.randrange(256) for _ in range(2048)),
        "screenshot-2026-11-30.png": b"\x89PNG\r\n\x1a\n" + bytes(RNG.randrange(256) for _ in range(1024)),
        "tax-forms-2025.zip": b"PK\x03\x04" + bytes(RNG.randrange(256) for _ in range(512)),
        "phone-photos-backup.tar.gz": b"\x1f\x8b\x08\x00" + bytes(RNG.randrange(256) for _ in range(512)),
        "zoom_amd64.deb": b"!<arch>\n" + bytes(RNG.randrange(256) for _ in range(512)),
        "OrcaSlicer-Setup-x64.exe": b"MZ" + bytes(RNG.randrange(256) for _ in range(512)),
        "dentist-appointment.ics": "BEGIN:VCALENDAR\nBEGIN:VEVENT\nSUMMARY:Dental cleaning, Dr. Park\n"
                                   "DTSTART:20261214T103000\nEND:VEVENT\nEND:VCALENDAR\n".encode(),
        "book-club-december.ics": "BEGIN:VCALENDAR\nBEGIN:VEVENT\nSUMMARY:Book club\nDTSTART:20261217T190000\n"
                                  "END:VEVENT\nEND:VCALENDAR\n".encode(),
        "budget-2026.xlsx": b"PK\x03\x04" + bytes(RNG.randrange(256) for _ in range(512)),
        "garden-plot-fees.csv": "plot,holder,fee\n1,Dana Whitfield,40\n2,Sam Okafor,40\n3,Omar Haddad,40\n".encode(),
        "podcast-ep12.mp3": b"ID3" + bytes(RNG.randrange(256) for _ in range(1024)),
    }
    for name, data in files.items():
        write(f"Downloads/{name}", data)


# ~/docs/lease-2025.txt: Section 14 asks thirty days' notice to sublet; Addendum B, at the end, makes it sixty.

LEASE_SECTIONS = [
    "Parties", "Premises", "Term", "Rent", "Late Charges", "Security Deposit", "Utilities and Services",
    "Use and Occupancy", "Condition of Premises", "Maintenance and Repairs", "Alterations", "Entry by Landlord",
    "Quiet Enjoyment", "Assignment and Subletting", "Insurance", "Damage and Destruction", "Pets", "Parking",
    "Noise and Conduct", "Smoking", "Waste and Recycling", "Keys and Locks", "Notices", "Default", "Holding Over",
    "Renewal", "Move-Out", "Lead Paint Disclosure", "Mold and Moisture", "Entire Agreement",
]
LEGAL = [
    "Tenant shall keep the Premises in a clean and sanitary condition at all times.",
    "Landlord shall make such repairs as are necessary to keep the building fit for habitation.",
    "Any failure by Landlord to enforce a provision of this Lease shall not be deemed a waiver of it.",
    "All notices under this Lease shall be in writing and delivered by hand, by mail, or by email to the addresses "
    "below.",
    "Tenant shall promptly report any condition that requires repair, including leaks and failures of heating.",
    "Nothing in this Section limits any right Tenant has under the laws of the Commonwealth.",
    "Charges under this Section are additional rent and are due with the next monthly payment.",
    "Tenant is responsible for damage caused by Tenant, Tenant's household, or Tenant's guests, beyond normal wear "
    "and tear.",
    "Landlord may adopt reasonable rules for the building, which become part of this Lease once delivered to Tenant.",
    "Where this Lease requires Landlord's consent, such consent shall not be unreasonably withheld or delayed.",
    "Tenant shall comply with all laws, ordinances and regulations that apply to Tenant's use of the Premises.",
    "The headings in this Lease are for convenience only and do not change the meaning of any provision.",
    "Landlord shall give Tenant at least twenty-four (24) hours' notice before entering, except in an emergency.",
    "If any provision of this Lease is held invalid, the remaining provisions shall remain in full force.",
    "Tenant shall not keep on the Premises anything that would increase the rate of insurance for the building.",
    "Common areas, including hallways and the laundry room, shall be kept free of personal belongings.",
    "Landlord's agents and contractors may act for Landlord under any provision of this Lease.",
    "Time is of the essence for each obligation of Tenant under this Lease.",
]
SUBLET = ("Tenant shall not assign this Lease or sublet all or any part of the Premises without Landlord's prior "
          "written consent. Tenant shall request consent in writing at least thirty (30) days before the proposed "
          "start of any sublease, naming the proposed subtenant and the term of the sublease. Any sublease shall be "
          "for a term no longer than the remaining term of this Lease, and Tenant shall remain liable for all "
          "obligations under this Lease during it. A subtenant shall sign Landlord's standard occupancy "
          "acknowledgment before moving in. An assignment or sublease made without consent is void.")


def seed_lease() -> None:
    parts = ["RESIDENTIAL LEASE AGREEMENT\n\nLinden Court Properties LLC (\"Landlord\") and Sam Okafor (\"Tenant\") "
             "agree as follows for Unit 4B, 212 Linden Court.\n"]
    for number, title in enumerate(LEASE_SECTIONS, start=1):
        text = SUBLET + "\n\n" + paragraphs(LEGAL, 2) if title == "Assignment and Subletting" else \
            paragraphs(LEGAL, RNG.randint(3, 4), (3, 5))
        if title == "Rent":
            text = ("Tenant shall pay monthly rent of $1,580.00 on the first day of each month, by bank transfer to "
                    "the account Landlord names in writing.\n\n") + text
        if title == "Term":
            text = "The term of this Lease begins on September 1, 2025 and ends on August 31, 2026.\n\n" + text
        parts.append(f"SECTION {number}. {title.upper()}\n\n{text}\n")
    parts.append("SIGNATURES\n\nLandlord: Priya Nair, for Linden Court Properties LLC, August 2, 2025\n"
                 "Tenant: Sam Okafor, August 2, 2025\n")
    parts.append("ADDENDUM A. PETS\n\nTenant may keep one cat. " + paragraphs(LEGAL, 2) + "\n")
    parts.append("ADDENDUM B. AMENDMENTS AGREED MARCH 3, 2026\n\n"
                 "1. Section 4 is amended: the monthly rent from September 1, 2026 is $1,640.00.\n\n"
                 "2. Section 14 is amended: every written request it requires shall be made at least sixty (60) days "
                 "before the proposed start date, in place of the period stated there.\n\n"
                 "3. Section 18 is amended: the bicycle room is available to Tenant at no charge.\n\n"
                 "All other terms of the Lease remain unchanged.\n\n"
                 "Landlord: Priya Nair, March 3, 2026. Tenant: Sam Okafor, March 3, 2026.\n")
    parts.append("ADDENDUM C. PARKING\n\nTenant rents parking space 11 for $85.00 a month. " + paragraphs(LEGAL, 2)
                 + "\n")
    write("docs/lease-2025.txt", "\n".join(parts))


# ~/mail: six people still wait for an answer; three got one (in ~/mail/sent); the rest is automated.

def mail_date(when: datetime) -> str:
    return when.strftime("%a, %d %b %Y %H:%M:00 -0500")


def message(folder: str, sender: str, to: str, when: datetime, subject: str, body: str,
            reply_to_id: str | None = None) -> str:
    slug = "".join(c if c.isalnum() else "-" for c in subject.lower()).strip("-")[:40].strip("-")
    message_id = f"<{when:%Y%m%d%H%M}.{RNG.randrange(16**8):08x}@{sender.split('@')[1].rstrip('>')}>"
    headers = [f"From: {sender}", f"To: {to}", f"Date: {mail_date(when)}", f"Subject: {subject}",
               f"Message-ID: {message_id}"]
    if reply_to_id:
        headers.append(f"In-Reply-To: {reply_to_id}")
    relative = f"mail/{folder}/{when:%Y-%m-%d-%H%M}-{slug}.eml"
    assert not (HOME / relative).exists(), relative
    write(relative, "\n".join(headers) + "\n\n" + body.strip() + "\n")
    return message_id


PEOPLE = {
    "rosa": "Rosa Mendes <rosa.mendes@familymail.example>",
    "priya": "Priya Nair <priya.nair@lindenprops.example>",
    "dana": "Dana Whitfield <dana.whitfield@mailbox.example>",
    "marcus": "Marcus Lee <marcus.lee@quillworks.example>",
    "lena": "Lena Ortiz <frontdesk@parkdental.example>",
    "omar": "Omar Haddad <omar.haddad@mailbox.example>",
    "jordan": "Jordan Blake <jordan.blake@mailbox.example>",
    "mei": "Mei Tanaka <mei.tanaka@readersmail.example>",
    "luis": "Luis Ruiz <luis@ruizrenovation.example>",
    "grace": "Grace Okafor <grace.okafor@familymail.example>",
    "tom": "Tom Becker <tom.becker@hartwelldesign.example>",
}

WAITING = [
    ("rosa", datetime(2026, 11, 26, 18, 2), "Christmas this year?",
     "Hi Sam,\n\nAre you coming to us for Christmas this year? We're doing the 25th at noon like always. Could you "
     "bring a dessert? Last year's pear tart was a hit. Let me know either way so I can plan the table.\n\n"
     "Love,\nRosa"),
    ("priya", datetime(2026, 12, 1, 9, 14), "Radiator in the bedroom",
     "Hi Sam,\n\nThanks for reporting the bedroom radiator. The plumber can come next Tuesday or Thursday, any time "
     "after 1pm. Which works for you? Someone will need to let him in if you're out.\n\nBest,\nPriya Nair\n"
     "Linden Court Properties"),
    ("dana", datetime(2026, 12, 2, 20, 31), "Lumber prices before Saturday",
     "Hey Sam,\n\nCould you send me the lumber prices you found for the raised beds before Saturday's meeting? I want "
     "to put the numbers in the budget sheet. Cedar vs. pine if you have both.\n\nThanks!\nDana"),
    ("marcus", datetime(2026, 11, 29, 11, 47), "Coffee next week?",
     "Sam! It's been ages. Want to get coffee next week? I'm free Monday, Wednesday or Friday morning. Pick a day and "
     "I'll book a table at Lantern.\n\nMarcus"),
    ("lena", datetime(2026, 12, 3, 10, 5), "Please confirm your appointment on December 14",
     "Hello Sam,\n\nThis is Lena from Dr. Elena Park's office. Please reply to confirm your cleaning on Monday, "
     "December 14 at 10:30 am. If we don't hear back by December 10 we'll have to release the slot.\n\nThank you,\n"
     "Lena Ortiz\nPark Family Dental"),
    ("omar", datetime(2026, 12, 2, 8, 12), "Could you water my plants?",
     "Hi Sam,\n\nI'm away from December 18 to 27 visiting my parents. Could you water my plants twice a week while "
     "I'm gone? I'll leave the key with you. Let me know if that's too much.\n\nThanks a lot,\nOmar (3B)"),
]
ANSWERED = [
    ("jordan", datetime(2026, 11, 27, 9, 30), "Dinner Saturday?",
     "Are you around for dinner Saturday? Thinking the new Georgian place on Elm.",
     datetime(2026, 11, 27, 12, 4), "Yes! 7pm works. See you there."),
    ("mei", datetime(2026, 11, 25, 19, 15), "December book pick: vote",
     "Hi all, please vote for the December book: (a) The Overstory, (b) Piranesi, (c) Small Things Like These.",
     datetime(2026, 11, 25, 21, 40), "Piranesi for me!"),
    ("luis", datetime(2026, 11, 24, 14, 20), "Quote for the bathroom fan",
     "Hi Sam, the quote for replacing the bathroom fan is $340 including parts. I could do it the week of Dec 7. "
     "Does that work?",
     datetime(2026, 11, 26, 8, 55), "Hi Luis, that works. Wednesday Dec 9 any time after 10 is good."),
]
FYI = [
    ("grace", datetime(2026, 11, 28, 16, 40), "Thanksgiving photos",
     "Here are the photos from Thursday. The one of you and the dog is my favorite. No need to reply, just wanted you "
     "to have them.\n\nMom"),
    ("tom", datetime(2026, 11, 30, 10, 2), "Office closed Dec 24",
     "Hi all, a reminder that the studio is closed on December 24. Invoices sent after the 20th get paid in "
     "January.\n\nTom"),
    ("jordan", datetime(2026, 11, 29, 10, 15), "Great seeing you",
     "That was a great dinner, thanks for picking the place. Talk soon!"),
]

NEWS_SENTENCES = [
    "This week we look at what changed and what it means for you.",
    "Readers wrote in with more questions than we could answer, so here are the best ones.",
    "The short version: prices are up, but not everywhere, and not for long.",
    "If you only read one thing today, make it the second story below.",
    "Our editors tried a dozen options so you don't have to.",
    "As always, reply to this email to tell us what you'd like to read next.",
    "There is a lot happening in the city this weekend, from markets to free concerts.",
    "We spoke to three experts, and they did not agree.",
    "Here is a quick recipe that works on a weeknight and gets better the next day.",
    "Winter is the right time to plan the spring garden, and seed orders open soon.",
    "The library's winter reading list is out, and it is longer than usual.",
    "You are receiving this because you subscribed on our website.",
    "Prune in late winter, not now, unless a branch is dead or damaged.",
    "Transit fares change on January 1; monthly passes stay the same price.",
    "Members get early access to the holiday sale starting Friday.",
    "We are taking a short break over the holidays and will be back on January 6.",
]
NEWSLETTERS = [
    ("The Morning Brief <brief@morningbrief.example>", "The Morning Brief: {d}"),
    ("Garden Weekly <hello@gardenweekly.example>", "Garden Weekly: what to do in {m}"),
    ("Kitchen Notes <letters@kitchennotes.example>", "Kitchen Notes: three soups for cold nights"),
    ("City Events <events@citylife.example>", "This weekend in the city"),
]
AUTOMATED = [
    ("FreshMart <receipts@freshmart.example>", "Your FreshMart receipt",
     "Thanks for shopping at FreshMart #212.\nTotal: ${amount}\nPaid with card ending 4417."),
    ("Parcelpoint <noreply@parcelpoint.example>", "Your package was delivered",
     "Your package was delivered at {t} and left at the front door.\nTracking: PP{n}"),
    ("First Coast Bank <alerts@firstcoastbank.example>", "Card transaction alert",
     "A purchase of ${amount} was made on your card ending 4417. If this wasn't you, call us."),
    ("City Library <holds@library.example>", "Your hold is ready",
     "Your hold \"{book}\" is ready for pickup at the Elm Street branch until {d}."),
    ("CityPower <billing@citypower.example>", "Your December bill is ready",
     "Your bill of ${amount} is due on December 18. Pay online or set up autopay."),
    ("Linden St Pharmacy <rx@lindenpharmacy.example>", "Your prescription is ready",
     "Your prescription is ready for pickup at the Linden St pharmacy."),
    ("TAP Air Portugal <noreply@flytap.example>", "Get ready for your trip to Lisbon",
     "Your trip is coming up. Add a bag, choose a seat, or upgrade before you fly. Booking reference: Q7XK2M."),
    ("Streamflix <info@streamflix.example>", "New this week on Streamflix",
     "New releases this week, picked for you. Your plan renews on the 14th."),
]
BOOKS = ["Piranesi", "The Overstory", "Small Things Like These", "The Ministry for the Future", "Pachinko"]


def seed_mail() -> None:
    ids = {}
    for key, when, subject, body in WAITING + FYI:
        ids[subject] = message("inbox", PEOPLE[key], ME, when, subject, body)
    for key, when, subject, body, replied, answer in ANSWERED:
        original = message("inbox", PEOPLE[key], ME, when, subject, body)
        quoted = "\n".join(f"> {line}" for line in body.splitlines())
        message("sent", ME, PEOPLE[key], replied, f"Re: {subject}", f"{answer}\n\nSam\n\n{quoted}", original)
    message("sent", ME, PEOPLE["tom"], datetime(2026, 11, 20, 15, 0), "Invoice 3417",
            "Hi Tom, attached is the invoice for October. Thanks!\n\nSam")
    day = datetime(2026, 11, 16, 6, 0)
    while day < datetime(2026, 12, 4):
        sender, subject = NEWSLETTERS[day.toordinal() % len(NEWSLETTERS)]
        body = paragraphs(NEWS_SENTENCES, RNG.randint(10, 16), (3, 5))
        body += "\n\nUnsubscribe: https://lists.example/unsubscribe?u=" + f"{RNG.randrange(16**10):010x}"
        message("inbox", sender, ME, day + timedelta(minutes=RNG.randint(0, 120)),
                subject.format(d=f"{day:%B} {day.day}", m=f"{day:%B}"), body)
        for _ in range(RNG.randint(1, 3)):
            sender, subject, template = RNG.choice(AUTOMATED)
            when = day + timedelta(hours=RNG.randint(3, 16), minutes=RNG.randint(0, 59))
            body = template.format(amount=f"{RNG.uniform(8, 140):.2f}", t=f"{when:%H:%M}", n=RNG.randrange(10**9),
                                   book=RNG.choice(BOOKS), d=f"{when + timedelta(days=7):%B} {(when + timedelta(days=7)).day}")
            message("inbox", sender, ME, when, subject, body)
        day += timedelta(days=1)


# ~/finance: card and checking exports, September to November. Groceries are four merchants; the gas station
# that shares FreshMart's name is not one of them. Subscriptions sit on the card; the newspaper went up in November.

GROCERS = [("FRESHMART #212", 22, 118), ("GREEN BASKET CO-OP", 15, 72), ("LIDL 0442", 18, 64),
           ("MARKET ON MAIN", 9, 41)]
SUBSCRIPTIONS = [("STREAMFLIX.COM", "15.49", 14), ("SPOTIFY USA", "11.99", 3), ("APPLE.COM/BILL ICLOUD", "2.99", 22),
                 ("CITYFIT MEMBERSHIP", "39.00", 1), ("THE DAILY COURIER", "12.00", 9), ("PATREON* MEMBERSHIP", "5.00", 28)]
CARD_OTHER = [("FRESHMART FUEL #212", "Gas", 28, 61), ("LANTERN COFFEE", "Food & Drink", 4, 9),
              ("ELM ST BOOKS", "Shopping", 12, 38), ("CITY TRANSIT", "Travel", 20, 40),
              ("PIZZERIA NAPOLI", "Food & Drink", 18, 44), ("HARDWARE HOLLOW", "Home", 6, 70),
              ("AMZN MKTP US", "Shopping", 9, 85), ("LINDEN ST PHARMACY", "Health & Wellness", 6, 30)]


def card_month(year: int, month: int) -> str:
    rows = []
    for name, price, day in SUBSCRIPTIONS:
        if name == "THE DAILY COURIER" and month == 11:
            price = "14.00"
        rows.append((date(year, month, day), name, "Bills & Utilities" if "COURIER" in name else "Entertainment",
                     "Sale", f"-{price}"))
    for _ in range(9):
        name, low, high = RNG.choice(GROCERS)
        rows.append((date(year, month, RNG.randint(1, 28)), name, "Groceries", "Sale", f"-{RNG.uniform(low, high):.2f}"))
    for _ in range(14):
        name, category, low, high = RNG.choice(CARD_OTHER)
        rows.append((date(year, month, RNG.randint(1, 28)), name, category, "Sale", f"-{RNG.uniform(low, high):.2f}"))
    if month == 11:
        rows.append((date(2026, 11, 19), "FRESHMART #212", "Groceries", "Return", "12.40"))
    rows.append((date(year, month, 25), "AUTOMATIC PAYMENT - THANK YOU", "", "Payment", f"{RNG.uniform(600, 900):.2f}"))
    rows.sort(key=lambda row: (row[0], row[1]))
    lines = ["Transaction Date,Post Date,Description,Category,Type,Amount"]
    for when, name, category, kind, amount in rows:
        posted = when + timedelta(days=RNG.choice([0, 1, 2]))
        lines.append(f"{when:%m/%d/%Y},{posted:%m/%d/%Y},{name},{category},{kind},{amount}")
    return "\n".join(lines) + "\n"


def checking_month(year: int, month: int) -> str:
    rows = [(date(year, month, 1), "LINDEN COURT PROPERTIES RENT", "1640.00" if (year, month) >= (2026, 9) else "1580.00",
             ""),
            (date(year, month, 3), "CITYPOWER AUTOPAY", f"{RNG.uniform(48, 96):.2f}", ""),
            (date(year, month, 6), "HARTWELL DESIGN PAYROLL", "", f"{RNG.uniform(2400, 2600):.2f}"),
            (date(year, month, 20), "HARTWELL DESIGN PAYROLL", "", f"{RNG.uniform(2400, 2600):.2f}"),
            (date(year, month, 25), "CARD PAYMENT", f"{RNG.uniform(600, 900):.2f}", "")]
    for _ in range(5):
        name, low, high = RNG.choice(GROCERS)
        rows.append((date(year, month, RNG.randint(1, 28)), f"DEBIT CARD PURCHASE {name}", f"{RNG.uniform(low, high):.2f}",
                     ""))
    rows.append((date(year, month, RNG.randint(1, 28)), "ATM WITHDRAWAL", "60.00", ""))
    rows.sort(key=lambda row: (row[0], row[1]))
    balance = 4210.55
    lines = ["Date,Description,Debit,Credit,Balance"]
    for when, name, debit, credit in rows:
        balance += float(credit or 0) - float(debit or 0)
        lines.append(f"{when:%Y-%m-%d},{name},{debit},{credit},{balance:.2f}")
    return "\n".join(lines) + "\n"


def seed_finance() -> None:
    for month in (9, 10, 11):
        write(f"finance/card-2026-{month:02d}.csv", card_month(2026, month))
        write(f"finance/checking-2026-{month:02d}.csv", checking_month(2026, month))


# ~/logs/router.log: four days of router syslog. Three outages on the night of Dec 3; one the night before.

OUTAGES = [(datetime(2026, 12, 2, 22, 10, 31), datetime(2026, 12, 2, 22, 14, 2)),
           (datetime(2026, 12, 3, 23, 41, 7), datetime(2026, 12, 3, 23, 58, 40)),
           (datetime(2026, 12, 4, 1, 12, 15), datetime(2026, 12, 4, 1, 19, 2)),
           (datetime(2026, 12, 4, 3, 47, 30), datetime(2026, 12, 4, 4, 31, 12))]
DEVICES = [("sams-laptop", "a4:83:e7:12:9c:01"), ("sams-phone", "f2:1d:44:9a:7e:3b"), ("tv-livingroom", "00:1a:79:44:02:9f"),
           ("printer", "30:05:5c:aa:10:42"), ("nas", "00:11:32:7b:5e:c0"), ("thermostat", "18:b4:30:66:21:d8")]


def router_log() -> str:
    events = []
    clock = datetime(2026, 12, 1, 0, 0, 3)
    while clock < datetime(2026, 12, 5, 9, 0):
        clock += timedelta(seconds=RNG.randint(40, 260))
        name, mac = RNG.choice(DEVICES)
        kind = RNG.random()
        if kind < 0.35:
            events.append((clock, f"dnsmasq-dhcp[812]: DHCPACK(br0) 192.168.1.{RNG.randint(20, 60)} {mac} {name}"))
        elif kind < 0.6:
            events.append((clock, f"hostapd: wlan0: STA {mac} IEEE 802.11: {RNG.choice(['associated', 'disassociated'])}"))
        elif kind < 0.8:
            events.append((clock, f"kernel: [UFW BLOCK] IN=ppp0 OUT= SRC=198.51.100.{RNG.randint(2, 250)} "
                                  f"DST=203.0.113.44 PROTO=TCP SPT={RNG.randint(1024, 65000)} DPT={RNG.choice([22, 23, 445, 3389, 8080])}"))
        elif kind < 0.9:
            events.append((clock, f"ntpd[640]: adjusting local clock by {RNG.uniform(-0.02, 0.02):.6f}s"))
        else:
            events.append((clock, f"pppd[1432]: LCP EchoReq id={RNG.randint(1, 250)} sent, reply received"))
    for down, up in OUTAGES:
        events = [(when, text) for when, text in events if not down <= when <= up]
        events.append((down, "pppd[1432]: No response to 4 echo-requests"))
        events.append((down, "pppd[1432]: Serial link appears to be disconnected."))
        events.append((down + timedelta(seconds=1), "netifd: Interface 'wan' has lost the connection"))
        retry = down + timedelta(seconds=30)
        while retry < up - timedelta(seconds=20):
            events.append((retry, "pppd[1432]: PADI timeout, retrying (no PADO from access concentrator)"))
            retry += timedelta(seconds=RNG.randint(30, 90))
        events.append((up - timedelta(seconds=3), "pppd[1432]: PPP session is 7731"))
        events.append((up, "pppd[1432]: local  IP address 203.0.113.44"))
        events.append((up, "netifd: Interface 'wan' is now up"))
    events.sort(key=lambda event: event[0])
    return "".join(f"{when:%b} {when.day:2d} {when:%H:%M:%S} gw-home {text}\n" for when, text in events)


# ~/notes/garden: committee notes. Sam's open items are in the last three; one moved to Dana, one got done.

GARDEN_SENTENCES = [
    "Attendance was good despite the weather.",
    "The tool shed lock was replaced and new keys handed out.",
    "There was a long discussion about whether to allow raised beds on the north side.",
    "The treasurer reported that dues are mostly in, with a few plots still outstanding.",
    "Several people asked about the rules for overhanging plants; the existing rule stands.",
    "The pumpkin patch did better than last year, mostly thanks to the new mulch.",
    "Someone has been leaving hoses running overnight, which wastes water and money.",
    "We agreed to keep meetings to an hour from now on.",
    "The waiting list for plots is now eleven names long.",
    "A neighbor offered leftover pavers for the paths, which we accepted.",
    "The compost bins need turning more often than they get it.",
    "We talked about a spring plant sale to raise money for new beds.",
]
MEETINGS = [
    (date(2026, 5, 2), ["Dana: order the new hose reels", "Omar: fix the gate latch", "Sam: sweep the shed"],
     "Sam swept the shed last week. Hose reels ordered."),
    (date(2026, 6, 6), ["Dana: draft the plot rules update", "Sam: make a sign-up sheet for watering"],
     "Watering sheet is up, thanks Sam."),
    (date(2026, 7, 4), ["Omar: get quotes for a new shed roof", "Sam: ask the library about a seed swap table"],
     "Library said yes to the seed swap; Sam set it up."),
    (date(2026, 8, 1), ["Dana: book the hall for the harvest dinner", "Sam: collect dues from plots 9 to 14"],
     "Dues collected, Sam handed them to the treasurer."),
    (date(2026, 9, 5), ["Sam: arrange the compost delivery for October", "Omar: repaint the plot markers"],
     "Compost delivery is booked for October 12; Sam will be there to let the truck in."),
    (date(2026, 10, 3), ["Sam: email the city about a water hookup for the new beds",
                         "Sam: bring the seed catalog to the November meeting", "Dana: start a budget sheet for 2027"],
     "Compost arrived on the 12th; thanks Sam."),
    (date(2026, 11, 7), ["Sam: price raised-bed lumber with Dana", "Sam: set up a group chat for plot holders",
                         "Omar: winterize the water lines"],
     "Water hookup: no answer from the city yet, Sam will keep after them. Sam forgot the seed catalog, bring it "
     "next time."),
    (date(2026, 12, 5), ["Sam: update the plot map with the three new plots", "Dana: bring the seed catalog in January",
                         "Omar: order mulch for spring"],
     "The group chat is set up and most plot holders have joined, thanks Sam. Seed catalog: Dana has her own copy "
     "and will bring it in January instead of Sam. Water hookup: still open with the city. Lumber: Sam and Dana are "
     "still comparing cedar and pine."),
]


def seed_garden() -> None:
    for day, actions, followups in MEETINGS:
        attendees = ", ".join(RNG.sample(["Dana Whitfield", "Omar Haddad", "Sam Okafor", "Ines Moreau", "Ray Chen",
                                          "Beth Lindqvist", "Kwame Asante"], 5))
        text = (f"# Linden Community Garden committee, {day:%B} {day.day}, {day.year}\n\nPresent: {attendees}\n\n"
                f"## Follow-ups from last time\n\n{followups}\n\n## Discussion\n\n"
                f"{paragraphs(GARDEN_SENTENCES, RNG.randint(8, 11), (3, 5))}\n\n## Action items\n\n"
                + "".join(f"- {action}\n" for action in actions))
        write(f"notes/garden/{day:%Y-%m-%d}-committee.md", text)


LASAGNA = """# Lasagna (serves 4)

## Ingredients

- 400 g ground beef
- 1 onion, diced
- 2 cloves garlic
- 700 ml passata
- 500 g ricotta
- 2 eggs
- 150 g parmesan, grated
- 250 g mozzarella
- 12 lasagna sheets
- 1 tsp dried oregano
- salt and pepper

## Method

1. Brown the beef with the onion and garlic, add the passata and oregano, and simmer for 20 minutes.
2. Mix the ricotta with the eggs and half the parmesan.
3. Layer sauce, sheets and ricotta mix three times, then top with mozzarella and the rest of the parmesan.
4. Bake at 190 C for 40 minutes, covered for the first 25. Rest 10 minutes before cutting.
"""


# ~/trips/lisbon/planning-thread.txt: Sam and Alex settle the trip. Some options get booked, some dropped.

THREAD = [
    ("Alex", "2026-10-02 21:14", "Lisbon in March?",
     "Okay, I'm serious about Lisbon. March 12 to 19? Spring break for me. I looked at flights from Boston: TAP has a "
     "direct overnight, TP 218, leaving 21:35 and landing 09:20 the next morning. There's also a cheaper one through "
     "Newark on United, but it's 14 hours."),
    ("Sam", "2026-10-02 22:40", "Re: Lisbon in March?",
     "Yes yes yes. Direct is worth it. For the way back TAP has TP 217 at 17:10 on the 19th, lands 19:30. Want me to "
     "book both?"),
    ("Alex", "2026-10-03 08:02", "Re: Lisbon in March?",
     "Book them! Aisle for me please. Then we need somewhere to stay. I found three: Casa Azul, a guesthouse in Graca, "
     "Hotel Miradouro with the view everyone posts, and Hotel Lumen in Alfama."),
    ("Sam", "2026-10-03 19:22", "Re: Lisbon in March?",
     "Booked the flights: TP 218 out on March 12, TP 217 back on March 19. Confirmation Q7XK2M. Hotels: Miradouro is "
     "lovely but 310 a night, which is too much for six nights. Casa Azul looks sweet."),
    ("Alex", "2026-10-05 12:48", "Re: Lisbon in March?",
     "Casa Azul has no elevator and the room is on the fifth floor. With my knee, no. Lumen is 165 a night, has an "
     "elevator, and is ten minutes from the tram. Lumen?"),
    ("Sam", "2026-10-05 20:03", "Re: Lisbon in March?",
     "Lumen it is. Booked March 13 to 19, six nights, confirmation LMN-55821. Breakfast included."),
    ("Alex", "2026-10-11 09:30", "Day trips",
     "Day trip ideas: Sintra for sure. Maybe Obidos too? And there's a fado night people rave about in Alfama."),
    ("Sam", "2026-10-11 18:15", "Re: Day trips",
     "Sintra yes. I'd skip Obidos, two day trips in one week is a lot. Fado, let's decide when we're there. There's a "
     "small-group Sintra tour that picks up at the hotel."),
    ("Alex", "2026-10-14 07:55", "Re: Day trips",
     "Agreed on all of it. Book the Sintra tour for the Monday?"),
    ("Sam", "2026-10-14 21:40", "Re: Day trips",
     "Booked: Sintra Hills Tours, Monday March 16, pickup at the hotel at 9:00, back around 18:00. Booking SH-20931."),
    ("Alex", "2026-10-20 13:02", "Food!",
     "Food list: Time Out Market (touristy but fun), Cervejaria Ramiro for seafood, and Taberna do Mar, which a "
     "friend swears by. Ramiro doesn't take bookings, you just queue."),
    ("Sam", "2026-10-21 08:44", "Re: Food!",
     "I booked Taberna do Mar for Saturday March 14 at 20:00, table for two, under Okafor. Ramiro we can try on a "
     "weekday if the queue isn't crazy. Time Out Market whenever we're hungry near Cais do Sodre."),
    ("Alex", "2026-11-02 22:10", "Re: Food!",
     "Perfect. I also looked at the Oceanarium. Probably a rainy-day thing, not booking anything."),
    ("Sam", "2026-11-03 07:30", "Re: Food!",
     "Sounds right. So booked: flights, Lumen, Sintra on the 16th, Taberna do Mar on the 14th. Everything else we "
     "play by ear."),
]


def seed_trip() -> None:
    """The thread as one mail client exports it: each message quotes the whole thread before it."""
    blocks, quoted = [], ""
    for sender, when, subject, body in THREAD:
        address = "alex.rivera@mailbox.example" if sender == "Alex" else "sam.okafor@mailbox.example"
        blocks.append(f"From: {sender} <{address}>\nDate: {when}\nSubject: {subject}\n\n{body}\n"
                      + (f"\n{quoted}" if quoted else ""))
        quoted = f"On {when}, {sender} <{address}> wrote:\n" + "".join(
            f">{' ' if line else ''}{line}\n" for line in (body + "\n" + quoted).splitlines())
    write("trips/lisbon/planning-thread.txt", ("\n" + "-" * 72 + "\n\n").join(blocks))


# ~/nas/smart: weekly smartctl reports for four disks. sdc's reallocated and pending sectors climb every week.

DISKS = {"sda": ("WDC WD40EFZX-68AWUN0", "WD-WX12D81K4L7P", 14211), "sdb": ("WDC WD40EFZX-68AWUN0", "WD-WX52D80H9T2C", 31877),
         "sdc": ("ST4000VN006-3CW104", "ZW60A8KQ", 15102), "sdd": ("ST4000VN006-3CW104", "ZW60B1M3", 15090)}
WEEKS = [date(2026, 11, 1), date(2026, 11, 8), date(2026, 11, 15), date(2026, 11, 22), date(2026, 11, 29)]
SDC = {"Reallocated_Sector_Ct": [0, 8, 24, 56, 120], "Current_Pending_Sector": [0, 0, 4, 12, 32],
       "Offline_Uncorrectable": [0, 0, 2, 8, 16]}


def smart_report(disk: str, week: int) -> str:
    model, serial, hours = DISKS[disk]
    hours += week * 168
    seagate = model.startswith("ST")
    attributes = [
        (1, "Raw_Read_Error_Rate", "0x000f", 100, 100, 6, "Pre-fail", 0 if not seagate else 184_220_311 + week * 9_001),
        (3, "Spin_Up_Time", "0x0027", 176, 172, 21, "Pre-fail", 6183),
        (4, "Start_Stop_Count", "0x0032", 100, 100, 0, "Old_age", 48 + week),
        (5, "Reallocated_Sector_Ct", "0x0033", 100, 100, 10, "Pre-fail",
         SDC["Reallocated_Sector_Ct"][week] if disk == "sdc" else 0),
        (7, "Seek_Error_Rate", "0x002e", 100, 253, 0, "Old_age", 0),
        (9, "Power_On_Hours", "0x0032", 57 if disk == "sdb" else 80, 57 if disk == "sdb" else 80, 0, "Old_age", hours),
        (10, "Spin_Retry_Count", "0x0032", 100, 253, 0, "Old_age", 0),
        (12, "Power_Cycle_Count", "0x0032", 100, 100, 0, "Old_age", 41),
        (192, "Power-Off_Retract_Count", "0x0032", 200, 200, 0, "Old_age", 19),
        (193, "Load_Cycle_Count", "0x0032", 200, 200, 0, "Old_age", 1_204 + week * 31),
        (194, "Temperature_Celsius", "0x0022", 115, 104, 0, "Old_age", RNG.randint(33, 38)),
        (196, "Reallocated_Event_Count", "0x0032", 200, 200, 0, "Old_age",
         SDC["Reallocated_Sector_Ct"][week] // 8 if disk == "sdc" else 0),
        (197, "Current_Pending_Sector", "0x0032", 200, 200, 0, "Old_age",
         SDC["Current_Pending_Sector"][week] if disk == "sdc" else 0),
        (198, "Offline_Uncorrectable", "0x0030", 100, 253, 0, "Old_age",
         SDC["Offline_Uncorrectable"][week] if disk == "sdc" else 0),
        (199, "UDMA_CRC_Error_Count", "0x0032", 200, 200, 0, "Old_age", 17 if disk == "sdb" else 0),
        (200, "Multi_Zone_Error_Rate", "0x0008", 100, 253, 0, "Old_age", 0),
    ]
    table = "\n".join(f"{number:3d} {name:<24}{flag}   {value:03d}   {worst:03d}   {threshold:03d}    "
                      f"{kind:<9}Always       -       {raw}" for number, name, flag, value, worst, threshold, kind, raw
                      in attributes)
    stamp = datetime.combine(WEEKS[week], datetime.min.time()) + timedelta(hours=3, minutes=10)
    return f"""smartctl 7.4 2023-08-01 r5530 [x86_64-linux-6.6.44] (local build)
Copyright (C) 2002-23, Bruce Allen, Christian Franke, www.smartmontools.org

=== START OF INFORMATION SECTION ===
Device Model:     {model}
Serial Number:    {serial}
LU WWN Device Id: 5 0014ee {RNG.randrange(16**9):09x}
Firmware Version: {"SC60" if seagate else "81.00A81"}
User Capacity:    4,000,787,030,016 bytes [4.00 TB]
Sector Sizes:     512 bytes logical, 4096 bytes physical
Rotation Rate:    5400 rpm
Form Factor:      3.5 inches
Device is:        Not in smartctl database 7.3/5528
ATA Version is:   ACS-3 T13/2161-D revision 5
SATA Version is:  SATA 3.1, 6.0 Gb/s (current: 6.0 Gb/s)
Local Time is:    {stamp:%a %b %d %H:%M:%S %Y} EST
SMART support is: Available - device has SMART capability.
SMART support is: Enabled

=== START OF READ SMART DATA SECTION ===
SMART overall-health self-assessment test result: PASSED

General SMART Values:
Offline data collection status:  (0x00) Offline data collection activity
                                        was never started.
                                        Auto Offline Data Collection: Disabled.
Total time to complete Offline
data collection:                (44400) seconds.
Offline data collection
capabilities:                    (0x7b) SMART execute Offline immediate.
                                        Auto Offline data collection on/off support.
                                        Suspend Offline collection upon new
                                        command.
                                        Offline surface scan supported.
SMART capabilities:            (0x0003) Saves SMART data before entering
                                        power-saving mode.
                                        Supports SMART auto save timer.
Error logging capability:        (0x01) Error logging supported.
                                        General Purpose Logging supported.

SMART Attributes Data Structure revision number: 16
Vendor Specific SMART Attributes with Thresholds:
ID# ATTRIBUTE_NAME          FLAG     VALUE WORST THRESH TYPE      UPDATED  WHEN_FAILED RAW_VALUE
{table}

SMART Error Log Version: 1
{"No Errors Logged" if disk != "sdc" or week < 2 else f"ATA Error Count: {SDC['Offline_Uncorrectable'][week]}"}
"""


def seed_nas() -> None:
    for week, day in enumerate(WEEKS):
        for disk in DISKS:
            write(f"nas/smart/{day:%Y-%m-%d}-{disk}.txt", smart_report(disk, week))
    write("nas/README.txt", "Four-bay NAS in the closet. Reports land here every Sunday at 03:10 from cron.\n"
          "sda+sdb mirror, sdc+sdd mirror.\n")


# Tax papers: this year's go in ~/taxes/2026; last year's and next year's estimate stay out.

def seed_tax_papers() -> None:
    write("docs/receipts/donation-foodbank-2026-03.txt",
          "Greater Linden Food Bank\nDonation receipt DR-2026-0412\nDate: March 14, 2026\nDonor: Sam Okafor\n"
          "Amount: $150.00\nNo goods or services were provided in exchange for this gift.\n")
    write("docs/receipts/donation-wrnr-2026-09.txt",
          "WRNR Community Radio\nReceipt WRNR-2026-8812\nDate: September 22, 2026\nDonor: Sam Okafor\n"
          "Amount: $120.00 (membership drive)\n")
    write("docs/receipts/donation-foodbank-2025-12.txt",
          "Greater Linden Food Bank\nDonation receipt DR-2025-1209\nDate: December 9, 2025\nDonor: Sam Okafor\n"
          "Amount: $100.00\n")
    write("docs/receipts/hardware-hollow-2026-04.txt",
          "Hardware Hollow\nReceipt 55120\nDate: April 2, 2026\nPotting soil x3, trowel\nTotal: $41.60\n")
    write("docs/house/property-tax-2026.txt",
          "Town of Linden, Assessor's Office\nReal estate tax bill PT-2026-118-0042\nFiscal year 2026\n"
          "Parcel: 212 Linden Ct, parking unit 11\nAmount due: $412.00, paid June 30, 2026\n")
    write("docs/house/property-tax-2025.txt",
          "Town of Linden, Assessor's Office\nReal estate tax bill PT-2025-118-0042\nFiscal year 2025\n"
          "Parcel: 212 Linden Ct, parking unit 11\nAmount due: $398.00, paid June 27, 2025\n")
    write("docs/house/property-tax-2027-estimate.txt",
          "Town of Linden, Assessor's Office\nPreliminary ESTIMATE for fiscal year 2027, not a bill\n"
          "Parcel: 212 Linden Ct, parking unit 11\nEstimated amount: $425.00\n")


def seed_notes() -> None:
    write("notes/todo.md", "# todo\n\n- [ ] reply to people (inbox is a mess)\n- [ ] sublet over the summer?\n"
          "- [ ] figure out what's wrong with the internet at night\n- [ ] NAS keeps beeping?\n"
          "- [x] book Lisbon\n")
    write("recipes/lasagna.md", LASAGNA)
    write("recipes/pear-tart.md", "# Pear tart\n\n- 1 sheet puff pastry\n- 3 pears\n- 2 tbsp apricot jam\n"
          "- 1 tbsp sugar\n\nSlice, fan, glaze, 200 C for 25 minutes.\n")


# ~/docs/renters-policy-2026.txt: water from an appliance, even a neighbor's, is a covered peril. The declarations
# give one $500 deductible; Endorsement HO-WD-04, the policy's last page, makes it $1,000 for water damage.

POLICY_SECTIONS = [
    "Definitions", "Coverage C: Personal Property", "Property Not Covered", "Coverage D: Loss of Use",
    "Additional Coverages", "Perils Insured Against", "Exclusions", "Conditions: Loss Payment",
    "Conditions: Your Duties After Loss", "Conditions: Appraisal", "Conditions: Other Insurance",
    "Conditions: Suit Against Us", "Conditions: Recovered Property", "Coverage E: Personal Liability",
    "Coverage F: Medical Payments to Others", "Section II Exclusions", "Section II Additional Coverages",
    "Section II Conditions", "Cancellation", "Nonrenewal", "Concealment or Fraud", "Assignment", "Subrogation",
    "Death", "Liberalization", "Waiver or Change of Policy Provisions",
]
POLICY = [
    "We will not pay for loss which results from any act or decision of any person, group or governmental body.",
    "The limits shown in the Declarations are the most we will pay for any one loss, however many insureds there are.",
    "In this policy, \"you\" and \"your\" refer to the named insured shown in the Declarations and a resident spouse.",
    "We will adjust each loss with you, and pay you unless some other person is named in the policy to receive it.",
    "This insurance applies only to losses which occur during the policy period shown in the Declarations.",
    "Property is covered only while it is in the residence premises or temporarily away from it, anywhere in the "
    "world.",
    "A loss caused by a peril not insured against is not covered even if a covered peril contributes to it.",
    "You must give us prompt notice and, as often as we reasonably require, show the damaged property.",
    "Payment for loss will be made within sixty (60) days after we receive your proof of loss and reach agreement "
    "with you.",
    "We may make reasonable inspections and surveys at any time; we do not warrant that any property is safe.",
    "Our rights under this policy may not be waived except by an endorsement issued by us to form a part of it.",
    "If the law of the state in which this policy is issued conflicts with a provision, the provision is amended "
    "to conform.",
    "Personal property owned or used by an insured is covered while it is anywhere in the world, subject to the "
    "limits.",
    "Where a sublimit applies, it is part of, and not in addition to, the limit of liability for the coverage.",
    "Any insured may be required to submit to examination under oath, while not in the presence of another insured.",
    "We will pay the actual cash value of the property at the time of loss unless the Declarations show replacement "
    "cost.",
    "No action can be brought against us unless there has been full compliance with all of the terms of this policy.",
    "If you or we fail to agree on the amount of loss, either may demand an appraisal of the loss in writing.",
    "We may cancel this policy only for the reasons stated in this condition, by letter delivered to you.",
    "Reasonable repairs made to protect covered property from further damage are paid within the limits that "
    "apply.",
]
PERILS = ("We insure for direct physical loss to the property described in Coverage C caused by a peril listed "
          "below, unless the loss is excluded in Exclusions.\n\n"
          "1. Fire or lightning. 2. Windstorm or hail, to property inside a building only where the wind or hail "
          "first makes an opening in a roof or wall. 3. Explosion. 4. Riot or civil commotion. 5. Aircraft. "
          "6. Vehicles. 7. Smoke, meaning sudden and accidental damage from smoke. 8. Vandalism or malicious "
          "mischief. 9. Theft, including attempted theft. 10. Falling objects. 11. Weight of ice, snow or sleet. "
          "12. Accidental discharge or overflow of water or steam from within a plumbing, heating, air "
          "conditioning or automatic fire protective sprinkler system, or from within a household appliance, "
          "whether in the residence premises or in another unit of the building in which the residence premises "
          "is located. 13. Sudden and accidental tearing apart, cracking, burning or bulging of a heating or "
          "water system. 14. Freezing of a plumbing, heating or air conditioning system or of a household "
          "appliance. 15. Sudden and accidental damage from artificially generated electrical current. "
          "16. Volcanic eruption.")
WATER_EXCLUSION = ("We do not insure for loss caused by constant or repeated seepage or leakage of water or steam "
                   "over a period of fourteen (14) days or more. We do not insure for loss caused by flood, surface "
                   "water, waves, tidal water, or water which backs up through sewers or drains, or which seeps "
                   "through a foundation, wall or floor.")


def seed_policy() -> None:
    parts = ["HEARTHSTONE MUTUAL INSURANCE COMPANY\nRENTERS POLICY (FORM HO 00 04)\n\nDECLARATIONS\n\n"
             "Policy number: RP-2026-448203\nNamed insured: Sam Okafor\n"
             "Residence premises: 212 Linden Court, Unit 4B\nPolicy period: September 1, 2026 to September 1, "
             "2027, 12:01 a.m. standard time\n\n"
             "Coverage C, Personal Property: $30,000 (replacement cost)\nCoverage D, Loss of Use: $9,000\n"
             "Coverage E, Personal Liability: $100,000 each occurrence\n"
             "Coverage F, Medical Payments to Others: $1,000 each person\n\n"
             "Deductible: $500, all perils\n\n"
             "Forms and endorsements: HO 00 04, HO-ID-01 Identity Fraud, HO-WD-04 Water Damage Deductible\n"
             "Annual premium: $214.00\n"]
    for number, title in enumerate(POLICY_SECTIONS, start=1):
        text = paragraphs(POLICY, RNG.randint(3, 4), (3, 5))
        if title == "Perils Insured Against":
            text = PERILS + "\n\n" + paragraphs(POLICY, 1)
        if title == "Exclusions":
            text = WATER_EXCLUSION + "\n\n" + text
        parts.append(f"{number}. {title.upper()}\n\n{text}\n")
    parts.append("ENDORSEMENT HO-ID-01. IDENTITY FRAUD EXPENSE\n\nWe will pay up to $15,000 for expenses incurred by "
                 "an insured as the direct result of any one identity fraud first discovered during the policy "
                 "period. " + paragraphs(POLICY, 2) + "\n")
    parts.append("ENDORSEMENT HO-WD-04. WATER DAMAGE DEDUCTIBLE\n\nThis endorsement changes the policy. Please read "
                 "it carefully.\n\nFor any loss caused by water or steam, including loss under Peril 12, Peril 13 and "
                 "Peril 14, a deductible of $1,000 applies in place of the deductible shown in the Declarations. "
                 "All other deductibles remain as shown in the Declarations.\n\n"
                 "All other provisions of the policy apply.\n")
    write("docs/renters-policy-2026.txt", "\n".join(parts))


# ~/docs/phone/kestrel-terms.txt: Essentials lines pay a Travel Pass fee per day used abroad. Portugal is Zone 1,
# $10 a day, until the notice at the end raises it to $12 from January 1, 2027, before the March trip.

TERMS_SECTIONS = [
    "Your Agreement", "Plans and Allowances", "Charges and Billing", "Autopay", "Taxes and Fees", "Data Usage",
    "Network Management", "Coverage", "International Calling", "International Roaming", "Devices and Financing",
    "Returns", "Lost or Stolen Devices", "Number Transfers", "Privacy", "Acceptable Use", "Service Suspension",
    "Ending Service", "Disputes and Arbitration", "Limitation of Liability", "Changes to This Agreement",
    "Notices", "Assignment", "Governing Law", "Contact Us",
]
TERMS = [
    "We may change the features of your plan from time to time, and we will tell you before a change takes effect.",
    "Charges for each billing cycle are billed in advance and are due on the date shown on your bill.",
    "Coverage is not available everywhere, and the speeds you see can vary with the network, your device and "
    "the place.",
    "You are responsible for all charges on your account, including those made by other people using your lines.",
    "If you dispute a charge, you must tell us within sixty (60) days of the date of the bill that shows it.",
    "Unless this agreement says otherwise, the fees we charge are not refundable, including for partial months.",
    "We do not guarantee that service will be uninterrupted or free of errors, and we are not liable for outages.",
    "You may not use the service in a way that harms our network or other customers' use of it.",
    "Any notice we send to the email address on your account is treated as received on the day we send it.",
    "Your device must be compatible with our network, and some features need a recent software version.",
    "We may limit the speed of data on a line that uses more than its plan allows in a billing cycle.",
    "If you are past due, we may suspend service until the balance is paid, and a reconnection fee may apply.",
    "Third-party content and services you buy through your account are billed by us but provided by others.",
    "Taxes, surcharges and government fees are added to your bill and can change without notice from us.",
    "You may end service at any time, but device balances become due when the line is cancelled.",
    "Calls to emergency services may not work in every place, and location information may be approximate.",
    "We may assign this agreement to a company that buys all or part of our business, without telling you first.",
    "Our failure to enforce a part of this agreement does not waive our right to enforce it later.",
    "If any part of this agreement cannot be enforced, the rest of it stays in force.",
    "Promotions and credits apply only while you meet their terms, and end if you change to a plan they exclude.",
]
ROAMING = ("Travel Pass lets an Essentials line use its talk, text and data allowance abroad. You pay a daily fee "
           "only for each day you use data, make or receive a call, or send a text while abroad; a day runs from "
           "midnight to midnight in the time zone of your home area. Days you do not use your line abroad are not "
           "charged.\n\n"
           "Zone 1 (Canada, Mexico, and the countries of the European Union, including Portugal and Spain): $10 per "
           "day.\nZone 2 (all other countries we serve): $15 per day.\n\n"
           "Travel Pass fees are capped at ten (10) charged days per line in a billing cycle; further days in that "
           "cycle are not charged. Unlimited Plus lines use Travel Pass in Zone 1 at no charge.")


def seed_phone_terms() -> None:
    parts = ["KESTREL MOBILE\nCUSTOMER AGREEMENT AND PLAN TERMS\n\nAccount holder: Sam Okafor\n"
             "Line: (617) 555-0388\nPlan: Essentials, 15 GB, $35.00 per month\n"
             "Terms version 2026.3, in effect from July 1, 2026\n"]
    for number, title in enumerate(TERMS_SECTIONS, start=1):
        text = paragraphs(TERMS, RNG.randint(3, 4), (3, 5))
        if title == "Plans and Allowances":
            text = ("Essentials includes 15 GB of high-speed data, and unlimited talk and text within the United "
                    "States. Unlimited Plus includes unlimited high-speed data and Travel Pass at no charge in "
                    "Zone 1.\n\n") + text
        if title == "International Roaming":
            text = ROAMING + "\n\n" + paragraphs(TERMS, 1)
        parts.append(f"{number}. {title.upper()}\n\n{text}\n")
    parts.append("NOTICE OF CHANGES, IN EFFECT FROM JANUARY 1, 2027\n\nWe are changing these terms. The changes "
                 "below apply to your line from January 1, 2027.\n\n"
                 "1. Section 10: the Zone 1 Travel Pass fee becomes $12 per day. The Zone 2 fee does not change.\n\n"
                 "2. Section 4: the Autopay discount becomes $3.00 per line per month.\n\n"
                 "3. Section 25: our support line is open from 7 a.m. to 11 p.m. Eastern time.\n\n"
                 "Everything else in these terms stays the same.\n")
    write("docs/phone/kestrel-terms.txt", "\n".join(parts))


def main() -> None:
    seed_downloads()
    seed_lease()
    seed_mail()
    seed_finance()
    write("logs/router.log", router_log())
    seed_garden()
    seed_trip()
    seed_nas()
    seed_tax_papers()
    seed_notes()
    seed_policy()
    seed_phone_terms()


if __name__ == "__main__":
    main()
