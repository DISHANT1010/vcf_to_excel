"""Core logic: VCF parsing, number formatting, Excel creation."""
import io
import re

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill


def decode_bytes(data: bytes) -> str:
    for enc in ("utf-8-sig", "utf-16", "latin-1"):
        try:
            return data.decode(enc)
        except (UnicodeDecodeError, UnicodeError):
            continue
    raise ValueError("Could not read the file. Is it a valid .vcf file?")


def parse_vcf(text: str):
    """Return contacts as dicts: {'name', 'phones': [..], 'email'}."""
    lines = []
    for line in text.splitlines():           # unfold folded lines
        if line.startswith((" ", "\t")) and lines:
            lines[-1] += line[1:]
        else:
            lines.append(line)

    contacts, cur = [], None
    for line in lines:
        line = line.strip()
        if not line:
            continue
        up = line.upper()
        if up == "BEGIN:VCARD":
            cur = {"name": "", "phones": [], "email": ""}
            continue
        if up == "END:VCARD":
            if cur is not None:
                contacts.append(cur)
            cur = None
            continue
        if cur is None or ":" not in line:
            continue
        key, value = line.split(":", 1)
        prop = key.split(";")[0].upper().split(".")[-1]
        value = value.strip()
        if prop == "FN" and not cur["name"]:
            cur["name"] = value
        elif prop == "N" and not cur["name"]:
            cur["name"] = " ".join(p for p in value.split(";") if p)
        elif prop == "TEL" and value:
            cur["phones"].append(value)
        elif prop == "EMAIL" and not cur["email"]:
            cur["email"] = value
    return contacts


def format_number(raw: str, country_code: str = "91") -> str:
    """851-199-1259 -> 918511991259 ; +918511991259 -> 918511991259"""
    digits = re.sub(r"\D", "", raw or "")
    if not digits:
        return ""
    if len(digits) == 10:
        digits = country_code + digits
    elif len(digits) == 11 and digits.startswith("0"):
        digits = country_code + digits[1:]
    elif digits.startswith("00" + country_code):
        digits = digits[2:]
    return digits


def parse_prefixes(text: str):
    """'079, 0261' -> ['079', '0261'] (digits only, empty items dropped)"""
    return [p for p in (re.sub(r"\D", "", x) for x in re.split(r"[,\s]+", text or "")) if p]


def national_digits(d: str, country_code: str) -> str:
    """Digits without the country code (and without a leading trunk 0)."""
    if d.startswith("00" + country_code):
        d = d[2 + len(country_code):]
    elif len(d) > 10 and d.startswith(country_code):
        d = d[len(country_code):]
    if len(d) == 11 and d.startswith("0"):
        d = d[1:]
    return d


def is_excluded(raw: str, country_code: str, helpline, landline, max_len=0) -> str:
    """Return 'helpline', 'landline', 'toolong' (wrong length) or '' for a raw phone string.

    The check runs on the original digits, before the country code is added,
    so 079-xxxxxxxx and 0261-xxxxxxx are caught, while a mobile number such
    as 79xxxxxxxx is never mistaken for a landline.
    """
    d = re.sub(r"\D", "", raw or "")
    if not d:
        return ""
    forms = [d]
    if len(d) >= 11:                              # also check without country code
        if d.startswith("00" + country_code):
            forms.append(d[2 + len(country_code):])
        elif d.startswith(country_code):
            forms.append(d[len(country_code):])
    for f in forms:
        if any(f.startswith(p) for p in helpline):
            return "helpline"
        if any(f.startswith(p) for p in landline):
            return "landline"
    if max_len and len(national_digits(d, country_code)) != max_len:
        return "toolong"          # shorter or longer than max_len digits (country code not counted)
    return ""


def build_rows(contacts, country_code="91", dedupe=True,
               helpline=(), landline=(), max_len=0):
    """Number = first phone that is not a helpline/landline number.
    Name, Phone2 and Email columns are removed. Returns (rows, stats)."""
    table, stats = [], {"helpline": 0, "landline": 0, "toolong": 0}
    for c in contacts:
        number, skipped = "", ""
        for p in c["phones"]:
            reason = is_excluded(p, country_code, helpline, landline, max_len)
            if reason:
                skipped = skipped or reason
                continue
            number = format_number(p, country_code)
            if number:
                break
        if not number and skipped:
            stats[skipped] += 1
        table.append({"Name": c["name"], "Number": number, "Phone2": "", "Email": c["email"]})

    for col in ("Name", "Phone2", "Email"):      # removed columns
        for row in table:
            row.pop(col, None)

    out, seen = [], set()
    for row in table:
        n = row["Number"]
        if not n:
            continue
        if dedupe:
            if n in seen:
                continue
            seen.add(n)
        out.append(row)
    return out, stats


def make_excel(rows) -> io.BytesIO:
    wb = Workbook()
    ws = wb.active
    ws.title = "Contacts"
    ws.append(["Number"])
    for cell in ws[1]:
        cell.font = Font(name="Arial", bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", start_color="1F4FD8")
        cell.alignment = Alignment(horizontal="center")
    for r in rows:
        ws.append([r["Number"]])
    for row in ws.iter_rows(min_row=2, max_col=1):
        for cell in row:
            cell.number_format = "@"             # keep as text
            cell.value = str(cell.value)
            cell.font = Font(name="Arial")
    ws.column_dimensions["A"].width = 20
    ws.freeze_panes = "A2"
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf


def convert(data: bytes, country_code="91", dedupe=True,
            helpline=(), landline=(), max_len=0):
    contacts = parse_vcf(decode_bytes(data))
    rows, stats = build_rows(contacts, country_code, dedupe, helpline, landline, max_len)
    return make_excel(rows), len(contacts), len(rows), stats
