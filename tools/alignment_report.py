"""The report on how the rules fit the standards, in Persian, written from the finished library."""
from __future__ import annotations

_RESULT = {
    "agrees": "مطابق",
    "agrees, condition left out": "مطابق، ولی یک شرط جا افتاده",
    "differs: superseded method": "نامطابق: روش منسوخ",
    "not checked": "بررسی نشد",
}
_ACCESS = {
    "read in the standard": "متن خود استاندارد",
    "public secondary source": "منبع عمومی دست‌دوم",
    "not read": "خوانده نشد",
}
_STATUS = {
    "current": "جاری", "no longer maintained": "بدون نگه‌داری", "superseded": "جایگزین‌شده", "withdrawn": "پس‌گرفته‌شده", "obsolete": "منسوخ", "revoked": "لغوشده",
    "not looked up": "ویرایش بررسی نشده",
}
_KIND = {"primary, free to read": "متن اصلی، رایگان", "secondary": "منبع دست‌دوم", "engineering": "قضاوت مهندسی این پروژه"}


def ltr(text):
    """Keep a Latin code or a formula readable inside right-to-left text."""
    return f"\u2066{text}\u2069" if text else ""


def digits(value):
    return str(value).translate(str.maketrans("0123456789.", "۰۱۲۳۴۵۶۷۸۹٫"))


def table(header, rows):
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    for row in rows:
        lines.append("| " + " | ".join(str(cell).replace("|", "\\|").replace("\n", " ") for cell in row) + " |")
    return "\n".join(lines)


def markdown(connection):
    def one(sql, *values):
        return connection.execute(sql, values).fetchone()[0]

    rules = one("SELECT COUNT(*) FROM rule")
    named = one("SELECT COUNT(DISTINCT rule_id) FROM rule_standard")
    under = one("SELECT COUNT(DISTINCT rule_id) FROM v_rule_standard")
    checked = one("SELECT COUNT(*) FROM alignment WHERE result <> 'not checked'")
    primary = one("SELECT COUNT(*) FROM alignment WHERE access = 'read in the standard' AND result <> 'not checked'")
    examples = one("SELECT COUNT(*) FROM recalculation")
    wrong = one("SELECT COUNT(*) FROM recalculation WHERE result <> 'agrees'")
    largest = one("SELECT MAX(ABS(deviation_percent)) FROM recalculation")
    automatic = one("SELECT COUNT(DISTINCT rule_id) FROM check_rule")
    checks = one("SELECT COUNT(*) FROM board_check")
    clauses = one("SELECT COUNT(*) FROM standard_clause WHERE kind <> 'deleted'")
    standards = one("SELECT COUNT(*) FROM standard")

    parts = ['<div dir="rtl" lang="fa">', "", "# تطبیق قوانین با استانداردهای طراحی", ""]
    parts.append(
        f"این گزارش را {ltr('tools/build_database.py')} از روی پایگاه‌داده می‌سازد. نقل‌قول‌ها کوتاه و بازنویسی شده‌اند؛ متن کامل بندها در جدول {ltr('standard_clause')} است.")
    parts += ["", "## خلاصه", ""]
    parts.append(table(("موضوع", "تعداد"), (
        ("قانون یکتا در مجموعه", digits(rules)),
        ("قانونی که خودش یا مدرکش از یک استاندارد نام می‌برد", digits(named)),
        ("قانونی که وظیفهٔ آن زیر دست‌کم یک استاندارد است", digits(under)),
        ("استاندارد ثبت‌شده با ویرایش و وضعیت", digits(standards)),
        ("بند شماره‌دار از استانداردهای رایگان (ECSS) در پایگاه‌داده", digits(clauses)),
        ("ادعای مقایسه‌شده با استاندارد", f"{digits(checked)} (از این تعداد {digits(primary)} مورد با متن خود استاندارد)"),
        ("مثال عددی که دوباره محاسبه شد", f"{digits(examples)} (ناسازگار: {digits(wrong)}؛ بیشترین اختلاف {digits(round(largest, 1))}٪ که از گِرد کردن است)"),
        ("بررسی خودکار Pi PCB و قانون‌های زیر پوشش آن", f"{digits(checks)} بررسی برای {digits(automatic)} قانون"),
    )))

    parts += ["", "## مقایسه با متن استاندارد", ""]
    rows = connection.execute("SELECT subject, topic_fa, standard_code, edition, clause, collection_says, standard_says, result, access, note_fa FROM alignment ORDER BY access <> 'read in the standard', id")
    parts.append(table(("قانون", "موضوع", "استاندارد و بند", "مجموعه می‌گوید", "استاندارد می‌گوید", "نتیجه", "یادداشت"), [
        (ltr(subject), topic, ltr(f"{code} {edition}, {clause}".rstrip(", ")), ltr(collection), ltr(standard), f"{_RESULT.get(result, result)} ({_ACCESS[access]})", note)
        for subject, topic, code, edition, clause, collection, standard, result, access, note in rows]))

    parts += ["", "## ارجاع به سندهای قدیمی", "",
              "این‌ها هنوز می‌توانند طبق قرارداد الزام‌آور باشند، ولی در طراحی جدید باید جایگزین یا دلیل استفاده ثبت شود.", ""]
    rows = connection.execute("SELECT code, status, replaced_by, group_concat(DISTINCT id) FROM v_outdated_reference GROUP BY code ORDER BY status, code")
    parts.append(table(("سند", "وضعیت", "جایگزین", "جای استفاده (قانون یا راهنما)"), [
        (ltr(code), _STATUS[status], ltr(replaced) if replaced else "ناشر جایگزینی معرفی نکرده است", ltr(places.replace(",", ", "))) for code, status, replaced, places in rows]))

    other = connection.execute(
        "SELECT rs.rule_id, rs.as_written, s.edition, s.published FROM rule_standard rs JOIN standard s ON s.code = rs.standard_code WHERE rs.edition_state = 'other edition' ORDER BY rs.standard_code").fetchall()
    if other:
        parts += ["", "## مدرک از ویرایشی غیر از ویرایش جاری", ""]
        parts.append(table(("قانون", "ویرایش استفاده‌شده", "ویرایش جاری"), [(ltr(rule), ltr(written), ltr(f"{edition}, {published}")) for rule, written, edition, published in other]))

    parts += ["", "## ویرایش‌هایی که باید زود دوباره بررسی شوند", "", "IEC پایان ثبات این ویرایش‌ها را سال ۲۰۲۶ اعلام کرده است؛ ممکن است ویرایش جدید نزدیک باشد.", ""]
    rows = connection.execute("SELECT code, title, edition, published FROM standard WHERE stable_until = '2026' ORDER BY code")
    parts.append(table(("استاندارد", "موضوع", "ویرایش"), [(ltr(code), ltr(title), ltr(f"{edition}, {published}")) for code, title, edition, published in rows]))

    parts += ["", "## پوشش به تفکیک گروه", ""]
    rows = connection.execute("SELECT group_name_fa, rules, naming_a_standard, under_a_standard, with_source, with_automatic_check, with_figures FROM v_coverage")
    parts.append(table(("گروه", "قانون", "نام استاندارد در قانون یا مدرک", "زیر یک استاندارد", "دارای منبع", "با بررسی خودکار", "دارای عدد"),
                       [(row[0], *(digits(value) for value in row[1:])) for row in rows]))

    parts += ["", "## پشتوانهٔ حدهای عددی Pi PCB", ""]
    rows = connection.execute(
        "SELECT l.key, l.quantity, l.document, l.edition, l.locator, l.access, (SELECT group_concat(check_id, ', ') FROM check_limit WHERE limit_key = l.key) FROM design_limit l ORDER BY l.key")
    parts.append(table(("حد", "کمیت", "سند", "محل", "نوع دسترسی", "بررسی"), [
        (ltr(key), ltr(quantity), ltr(f"{document}, {edition}"), ltr(locator), _KIND.get(access, access), ltr(used or "calculator")) for key, quantity, document, edition, locator, access, used in rows]))

    parts += ["", "## محدودیت‌ها", ""]
    parts.append("- بیشتر استانداردهای IPC، IEC و ISO فروشی‌اند و متنشان باز نشد؛ برای آن‌ها فقط ویرایش، وضعیت و منبع عمومی دست‌دوم ثبت شده است.")
    parts.append(f"- وضعیت ویرایش‌ها از صفحهٔ مجموعه با تاریخ {ltr(one('SELECT value FROM meta WHERE key = ?', 'standards_status_read_on'))} آمده است؛ برای IPC با نسخهٔ ذخیره‌شدهٔ جدول ناشر هم مقایسه شد.")
    parts.append("- «مطابق» یعنی عدد یا شرطِ گفته‌شده همان عدد استاندارد است، نه اینکه برد شما با آن استاندارد انطباق دارد.")
    parts.append("- ECSS برای تجهیزات فضایی نوشته شده و برای برد تجاری الزام‌آور نیست؛ اینجا به‌عنوان مرجع سخت‌گیرانه‌ای که رایگان و کامل است استفاده شده.")
    parts += ["", "</div>", ""]
    return "\n".join(parts)
