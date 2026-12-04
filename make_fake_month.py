"""Builds fake_month.json: one made-up lab, 30 patients, October + November 2026.

All names, phone numbers and values are invented. Run:  python make_fake_month.py

Each section uses the same shapes the calculators take:
  messages      -> month_messages / journey_table / patient_state
  reports       -> retest_due (plus values for before_after / pick_condition)
  report_ids + delivery_rows -> delivery_summary
  handovers     -> {"reason", "phone", "name"}
  hours         -> after_hours
"""
import json
from pathlib import Path

OUT = Path(__file__).with_name("fake_month.json")
IST = "+05:30"
SHARED_PHONE = "919876543214"   # one family number, two names (P13, P14)
TEST_PHONE = "919999000001"     # test number, must never be counted


def ts(token, default_time="11:00"):
    """'11-14@06:59' -> '2026-11-14T06:59:00+05:30'. Full timestamps pass through."""
    if token.startswith("2026-"):
        return token
    day, _, hm = token.partition("@")
    return f"2026-{day}T{hm or default_time}:00{IST}"


def phone(n):
    return f"9198100000{n:02d}"


# id, name, sex, first report (month-day), phone override, message days
# A message token is "MM-DD" (11:00 IST), "MM-DD@HH:MM", or a full timestamp.
PATIENTS = [
    (1, "Rohan Mehta", "M", "10-01", None, ["10-02", "10-12", "10-22", "11-01", "11-10", "11-20", "11-27"]),
    (2, "Priya Nair", "F", "10-02", None, ["10-03", "10-15", "10-27", "11-06", "11-18"]),
    (3, "Amit Verma", "M", "10-03", None, ["10-04", "10-16", "10-28", "11-09", "11-21"]),
    (4, "Kavita Joshi", "F", "10-05", None, ["10-06", "10-18", "10-30", "11-10", "11-22", "11-29"]),
    (5, "Manoj Bhatt", "M", "10-06", None, ["10-07", "10-19", "10-31", "11-12", "11-23"]),
    (6, "Deepa Rao", "F", "10-07", None, ["10-08", "10-20", "11-01", "11-13", "11-24"]),
    (7, "Suresh Kumar", "M", "10-08", None, ["10-09", "10-21", "11-02", "11-12", "11-22"]),
    (8, "Pooja Shah", "F", "10-09", None, ["10-10", "10-22", "11-03"]),
    (9, "Nitin Desai", "M", "10-12", None, ["10-13", "10-25", "11-05", "11-17", "11-28"]),
    (10, "Rekha Menon", "F", "10-13", None, ["10-14", "10-26", "11-07", "11-19"]),
    (11, "Anil Kapoor", "M", "10-14", None, ["10-15", "10-27", "11-08", "11-20", "11-30"]),
    (12, "Shilpa Naik", "F", "10-15", None, ["10-16", "10-28", "11-09"]),
    (13, "Sunita Sharma", "F", "11-03", SHARED_PHONE, ["11-03", "11-05"]),
    (14, "Anjali Sharma", "F", "11-03", SHARED_PHONE, ["11-04"]),
    (15, "Test User", "M", "11-02", TEST_PHONE, ["11-03", "11-10@23:40", "11-12"]),
    (16, "Dilip Kumar", "M", "10-05", None, ["10-05", "10-13", "11-02", "11-03"]),
    (17, "Neha Gupta", "F", "10-08", None, []),
    (18, "Ramesh Iyer", "M", "08-10", None, ["10-12", "10-22", "11-04"]),
    (19, "Geeta Rao", "F", "08-20", None, []),
    (20, "Vikram Singh", "M", "11-04", None, ["11-04", "11-06", "2026-11-16T16:45:00Z"]),
    (21, "Meera Das", "", "11-09", None, ["11-10", "11-20@22:40"]),
    (22, "Farhan Ali", "M", "11-12", None, ["11-13", "11-14@06:59"]),
    (23, "Lakshmi Pandey", "F", "11-18", None, ["11-19", "11-23@22:00"]),
    (24, "Arun Pillai", "M", "11-26", None, ["11-27", "11-29@18:10"]),
    (25, "Swati Kulkarni", "F", "10-12", None, ["10-13", "10-25", "11-04", "11-16", "11-28"]),
    (26, "Harish Patel", "M", "10-14", None, ["10-15", "10-27", "11-08", "11-21"]),
    (27, "Divya Menon", "F", "10-20", None, ["10-21"]),
    (28, "Sanjay Reddy", "M", "10-22", None, ["10-23", "11-04", "11-13", "11-25"]),
    (29, "Kiran Bose", "M", "10-27", None, ["10-27", "11-10", "11-12"]),
    (30, "Anita Desai", "F", "10-28", None, ["10-29", "11-07", "11-18"]),
]

HBA1C = {1: (8.2, 7.6), 2: (7.4, 7.3), 3: (9.1, 8.2), 4: (6.9, 6.6), 5: (7.7, 7.9), 6: (8.5, 7.8),
         7: (7.0, 6.7), 8: (8.8, 8.6), 9: (7.5, 6.9), 10: (6.8, 6.8), 11: (9.4, 8.5), 12: (7.2, 7.0)}
VITD = {1: (14, 22), 2: (18, 20), 3: (12, 25), 4: (22, 27), 5: (16, 15), 6: (20, 31),
        7: (19, 24), 8: (25, 28), 9: (11, 30), 10: (21, None)}
RETEST_DAY = {1: "11-16", 2: "11-17", 3: "11-18", 4: "11-19", 5: "11-20", 6: "11-23",
              7: "11-24", 8: "11-25", 9: "11-26", 10: "11-27", 11: "11-28", 12: "11-29"}

D = "Vitamin D (25-OH)"


def report(rid, n, day, tests, values):
    return {"report_id": rid, "patient": f"P{n:02d}", "report_at": ts(day + "@10:00"),
            "tests": tests, "values": values}


def build_reports():
    out = []
    first_day = {p[0]: p[3] for p in PATIENTS}
    for n in range(1, 13):
        tests, values = ["HbA1c"], {"hba1c": f"{HBA1C[n][0]} %"}
        if n <= 10:
            tests.append(D)
            values["vitamin_d"] = f"{VITD[n][0]} ng/mL"
        out.append(report(f"R30{n:02d}", n, first_day[n], tests, values))
        if n == 10:   # the same report was sent twice -> appears twice, not a retest
            out.append(report(f"R30{n:02d}", n, first_day[n], tests, values))
    for n in range(1, 13):
        tests, values = ["HbA1c"], {"hba1c": f"{HBA1C[n][1]} %"}
        if n <= 9:
            tests.append(D)
            values["vitamin_d"] = f"{VITD[n][1]} ng/mL"
        out.append(report(f"R31{n:02d}", n, RETEST_DAY[n], tests, values))

    out += [
        report("R3013", 13, "11-03", ["TSH", D, "Haemoglobin (Hb%)"],
               {"tsh": "5.2 mIU/L", "vitamin_d": "18 ng/mL", "hb": "11.4 g/dL"}),
        report("R3014", 14, "11-03", [D, "Haemoglobin"], {"vitamin_d": "26 ng/mL", "hb": "12.8 g/dL"}),
        report("R3015", 15, "11-02", [D], {"vitamin_d": "20 ng/mL"}),          # test number
        report("R3115", 15, "11-25", [D], {"vitamin_d": "28 ng/mL"}),          # test number retest
        report("R3016", 16, "10-05", ["HbA1c"], {"hba1c": "6.8 %"}),
        report("R3017", 17, "10-08", ["TSH", "LDL Cholesterol"], {"tsh": "3.1 mIU/L", "ldl": "118 mg/dL"}),
        report("R3018", 18, "08-10", ["Glycosylated Haemoglobin (HbA1c)"], {"hba1c": "7.9 %"}),
        report("R3019", 19, "08-20", ["Vitamin B12", "Haemoglobin"], {"b12": "310 pg/mL", "hb": "13.5 g/dL"}),
        report("R3020", 20, "11-04", ["Haemoglobin"], {"hb": "12.5 g/dL"}),
        report("R3021", 21, "11-09", ["Hemoglobin"], {"hb": "12.5 g/dL"}),
        report("R3022", 22, "11-12", ["LDL Cholesterol", "Triglycerides"], {"ldl": "142 mg/dL"}),
        report("R3023", 23, "11-18", ["TSH", "Haemoglobin"], {"tsh": "N/A", "hb": "12.4 g/dL"}),
        report("R3024", 24, "11-26", ["Vitamin B12"], {"b12": "<150 pg/mL"}),
        report("R3025", 25, "10-12", ["HbA1c", "Haemoglobin"], {"hba1c": "6.2 %", "hb": "13.1 g/dL"}),
        report("R3026", 26, "10-14", ["Cholesterol"], {"ldl": "128 mg/dL"}),
        report("R3027", 27, "10-20", ["Haemoglobin (Hb%)"], {"hb": "12.2 g/dL"}),
        report("R3028", 28, "10-22", [D], {"vitamin_d": "34 ng/mL"}),
        report("R3029", 29, "10-27", ["HbA1c", "Serum Creatinine"], {"hba1c": "5.9 %"}),
        report("R3030", 30, "10-28", ["Haemoglobin"], {"hb": "11.8 g/dL"}),
    ]
    return out


def delivery(prefix, rid, steps):
    return [{"file_name": f"{prefix}_report_{rid}.pdf", "status": s, "error_code": c} for s, c in steps]


def build_delivery_rows():
    rows = []
    for prefix, rid, steps in [
        ("blood", "R3101", [("sent", None), ("delivered", None), ("read", None)]),
        ("lab", "R3102", [("sent", None), ("delivered", None)]),
        ("blood", "R3103", [("delivered", None)]),
        ("lab", "R3104", [("failed", 131026)]),                                    # failed: not on WhatsApp
        ("blood", "R3105", [("read", None)]),
        ("lab", "R3106", [("sent", None)]),                                        # no tick
        ("blood", "R3107", [("delivered", None)]),
        ("lab", "R3108", [("failed", 131047)]),                                    # failed: 24h window
        ("blood", "R3109", [("sent", None), ("delivered", None)]),
        ("lab", "R3110", [("failed", 131026), ("sent", None), ("delivered", None)]),  # failed, retry worked
        ("blood", "R3111", [("delivered", None)]),
        ("lab", "R3112", [("read", None)]),
        ("blood", "R3013", [("sent", None), ("delivered", None), ("sent", None), ("delivered", None)]),  # sent twice
        ("blood", "R3014", [("delivered", None)]),
        ("blood", "R3015", [("delivered", None)]),                                 # test number
        ("lab", "R3020", [("delivered", None)]),
        # R3021: no rows at all -> no tick
        ("lab", "R3022", [("failed", 131026)]),
        ("blood", "R3023", [("delivered", None)]),
        ("lab", "R3024", [("read", None)]),
        ("blood", "R3115", [("read", None)]),                                      # test number
    ]:
        rows += delivery(prefix, rid, steps)
    rows.append({"file_name": "smart_report_A99.pdf", "status": "read", "error_code": None})  # not a lab file
    return rows


HANDOVERS = [
    {"reason": "Inquiry about home sample collection charges and slots for liver test in Kanpur.",
     "phone": SHARED_PHONE, "name": "Sunita Sharma"},
    {"reason": "User wants to speak with a doctor before booking a test.",
     "phone": SHARED_PHONE, "name": "Anjali Sharma"},
    {"reason": "User wants to book a CBC test.", "phone": phone(20), "name": "Vikram Singh"},
    {"reason": "Inquiry about liver test pricing", "phone": phone(21), "name": "Meera Das"},
    {"reason": "Mujhe ghar pe sample dena hai", "phone": phone(22), "name": "Farhan Ali"},
    {"reason": "User requested a diet plan.", "phone": phone(23), "name": "Lakshmi Pandey"},
    {"reason": "Seene mein dard hai, emergency", "phone": phone(24), "name": "Arun Pillai"},
    {"reason": "Need a slot for Sunday morning pickup", "phone": phone(25), "name": "Swati Kulkarni"},
    {"reason": "User wants to book a CBC test.", "phone": TEST_PHONE, "name": "Test User"},   # test number
]

HOURS = {"mon": ["07:00", "22:00"], "tue": ["07:00", "22:00"], "wed": ["07:00", "22:00"],
         "thu": ["07:00", "22:00"], "fri": ["07:00", "22:00"], "sat": ["07:00", "22:00"],
         "sun": ["07:00", "17:00"]}
INTERVALS = {"hba1c": 90, "lipid": 90, "tsh": 90, "vitamin_d": 90, "b12": 90, "cbc": 60}

TRAPS = [
    "P13 Sunita Sharma and P14 Anjali Sharma share one phone number: two patients, not a retest",
    "P24 sent a message on Sunday 29 Nov at 18:10 (after hours)",
    "P16 comes back after 20 quiet days (13 Oct -> 2 Nov)",
    "P17 never replies",
    "Vitamin D has only 9 real retest pairs (P01-P09); P10's single report is sent twice, and the family and test number could add false pairs",
    "R3104, R3108 and R3022 failed delivery; R3110 failed once, then delivered on retry",
    "R3013 was sent twice (4 delivery rows); R3010 appears twice in reports",
    "P15 (919999000001) is a test number and must not be counted anywhere",
    "Edge cases: P29 returns after exactly 14 days, P18 after 13 days, P05 messaged on 31 Oct (not in 'same days last month' on 30 Nov)",
    "After-hours messages: Mon 23 Nov 22:00 (P23), Sat 14 Nov 06:59 (P22), Fri 20 Nov 22:40 (P21), 16 Nov 16:45Z = 22:15 IST (P20)",
]


def build():
    patients, messages = [], []
    for n, name, sex, first, phone_override, days in PATIENTS:
        pid = f"P{n:02d}"
        patients.append({"patient": pid, "name": name, "phone": phone_override or phone(n),
                         "sex": sex, "first_report": ts(first + "@10:00")})
        messages += [{"patient": pid, "at": ts(d)} for d in days]
    messages.sort(key=lambda m: m["at"].replace("2026-11-16T16:45:00Z", "2026-11-16T22:15:00+05:30"))

    reports = build_reports()
    report_ids = (["R31%02d" % n for n in range(1, 13)] + ["R3013", "R3014", "R3015"]
                  + ["R3020", "R3021", "R3022", "R3023", "R3024", "R3115"])
    return {
        "lab": "Demo Lab (made-up data)",
        "month": "2026-11",
        "previous_month": "2026-10",
        "today": "2026-11-30",
        "now": "2026-11-30T12:00:00+05:30",
        "hours": HOURS,
        "intervals": INTERVALS,
        "patients": patients,
        "messages": messages,
        "reports": reports,
        "report_ids": report_ids,
        "delivery_rows": build_delivery_rows(),
        "handovers": HANDOVERS,
        "traps_included": TRAPS,
    }


def dump(data):
    parts = []
    for key, value in data.items():
        if isinstance(value, list) and value and isinstance(value[0], dict):
            body = ",\n".join("    " + json.dumps(v, ensure_ascii=False) for v in value)
            parts.append(f'  {json.dumps(key)}: [\n{body}\n  ]')
        else:
            parts.append(f'  {json.dumps(key)}: {json.dumps(value, ensure_ascii=False)}')
    return "{\n" + ",\n".join(parts) + "\n}\n"


if __name__ == "__main__":
    data = build()
    text = dump(data)
    json.loads(text)  # make sure it is valid JSON
    OUT.write_text(text, encoding="utf-8")
    print(f"wrote {OUT.name}: {len(data['patients'])} patients, {len(data['messages'])} messages, "
          f"{len(data['reports'])} reports, {len(data['delivery_rows'])} delivery rows, "
          f"{len(data['handovers'])} handovers")
