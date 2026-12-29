<div dir="rtl" lang="fa">

# تطبیق قوانین با استانداردهای طراحی

این گزارش را ⁦tools/build_database.py⁩ از روی پایگاه‌داده می‌سازد. نقل‌قول‌ها کوتاه و بازنویسی شده‌اند؛ متن کامل بندها در جدول ⁦standard_clause⁩ است.

## خلاصه

| موضوع | تعداد |
|---|---|
| قانون یکتا در مجموعه | ۲۰۰۱ |
| قانونی که خودش یا مدرکش از یک استاندارد نام می‌برد | ۱۳۱ |
| قانونی که وظیفهٔ آن زیر دست‌کم یک استاندارد است | ۱۱۹۳ |
| استاندارد ثبت‌شده با ویرایش و وضعیت | ۱۷۸ |
| بند شماره‌دار از استانداردهای رایگان (ECSS) در پایگاه‌داده | ۷۵۷ |
| ادعای مقایسه‌شده با استاندارد | ۲۹ (از این تعداد ۱۶ مورد با متن خود استاندارد) |
| مثال عددی که دوباره محاسبه شد | ۷۸ (ناسازگار: ۰؛ بیشترین اختلاف ۸٫۱٪ که از گِرد کردن است) |
| بررسی خودکار Pi PCB و قانون‌های زیر پوشش آن | ۴۴ بررسی برای ۷۳ قانون |

## مقایسه با متن استاندارد

| قانون | موضوع | استاندارد و بند | مجموعه می‌گوید | استاندارد می‌گوید | نتیجه | یادداشت |
|---|---|---|---|---|---|---|
| ⁦B06⁩ | عرض و فاصلهٔ ترک بیرونی، تلرانس اسیدکاری، نسبت عمق به قطر سوراخ | ⁦ECSS-Q-ST-70-12 C Rev.1, 30 April 2025, 7.4.2, 7.4.3, 7.3.5a; tables 7-3 and 7-4⁩ | ⁦0.16 mm up to 70 µm copper, 0.24 mm for 70-95 µm, ±20 % etching, aspect ratio at most 7⁩ | ⁦160 µm (17-70 µm), 240 µm (70-95 µm) at normal pitch, ±20 %, aspect ratio <= 7⁩ | مطابق (متن خود استاندارد) |  |
| ⁦B05⁩ | فاصله تا لبه، سوراخ و قطعهٔ مکانیکی؛ نوار بدون قطعه | ⁦ECSS-Q-ST-70-12 C Rev.1, 30 April 2025, 14.3.1, table 14-1; 14.3.2c⁩ | ⁦0.7 mm track to edge, 0.4 mm to an unplated hole, 1.0 mm to mechanical parts, 5 mm without components⁩ | ⁦A1 0.7 mm, A3 0.4 mm, A2 1.0 mm permitted and 2.0 mm recommended, strip should be >= 5 mm⁩ | مطابق (متن خود استاندارد) | عدد توصیه‌شدهٔ ۲٫۰ میلی‌متر برای قطعهٔ مکانیکی در متن قانون نیامده است. |
| ⁦D03⁩ | فاصلهٔ پایه و بدنهٔ رسانای قطعه تا اطراف | ⁦ECSS-Q-ST-70-12 C Rev.1, 30 April 2025, 14.3.2, table 14-2⁩ | ⁦0.5 mm permitted, 1.0 mm recommended⁩ | ⁦B3: 0.5 mm permitted, 1.0 mm recommended⁩ | مطابق (متن خود استاندارد) |  |
| ⁦P08⁩ | فاصلهٔ عایقی از ۳۱ تا ۵۰۰ ولت | ⁦ECSS-Q-ST-70-12 C Rev.1, 30 April 2025, 13.8.2, table 13-3⁩ | ⁦Outer uncoated 5 µm/V and 0.5 mm, outer coated 2 µm/V and 0.16 mm, inner 1 µm/V and 0.15 mm⁩ | ⁦The same three pairs, as manufactured; hole wall to hole wall 2 µm/V and 350 µm⁩ | مطابق (متن خود استاندارد) | این اعداد برای برد ساخته‌شده‌اند؛ برای فاصلهٔ ترسیمی باید تلرانس اسیدکاری اضافه شود. اعداد Open Compute همین قانون بررسی نشد. |
| ⁦P12⁩ | جریان مجاز ترک و ویا | ⁦ECSS-Q-ST-70-12 C Rev.1, 30 April 2025, 13.6.2a-b, 13.6.3a, c, f, g, 13.6.4.2a⁩ | ⁦IPC-2152, rise at most 10 °C and preferably 5 °C, external current reduced by 10 %, tracks under 25 mm apart count together, via rated as a track of equal section, board over 1.5 mm thick and 75 mm x 75 mm⁩ | ⁦The same seven provisions⁩ | مطابق (متن خود استاندارد) | در قانون نیامده: ویای متصل به صفحهٔ مسی می‌تواند تا ۵ برابر جریان بگیرد (13.6.4.2c) و برای برد ۱٫۵ تا ۱٫۸ میلی‌متری ۲۰٪ به افزایش دما اضافه می‌شود (13.6.4.2b). |
| ⁦X03⁩ | شعاع خم ثابت برد منعطف | ⁦ECSS-Q-ST-70-12 C Rev.1, 30 April 2025, 8.6.2a⁩ | ⁦At least 12 times the total thickness for two-sided flex, 50 µm laminate, 35 µm copper⁩ | ⁦>= 12 x total thickness for that construction, static use only⁩ | مطابق (متن خود استاندارد) |  |
| ⁦X04⁩ | حریم خم و مرز بخش صلب و منعطف | ⁦ECSS-Q-ST-70-12 C Rev.1, 30 April 2025, 8.6.2d, 9.5a, b, d⁩ | ⁦2 mm from terminations, 1.5 mm from the rigid edge, hole walls 2 mm inside, tracks straight for 1 mm on both sides⁩ | ⁦The same four distances⁩ | مطابق (متن خود استاندارد) |  |
| ⁦X07⁩ | لایهٔ پوششی و پدها در مرز صلب و منعطف | ⁦ECSS-Q-ST-70-12 C Rev.1, 30 April 2025, 9.4c, 9.4e, 9.6a⁩ | ⁦Cover layer at least 1.5 mm into the rigid part, not over internal via pads; pads 0.6 mm larger than the drill⁩ | ⁦The same three provisions⁩ | مطابق (متن خود استاندارد) | بند 9.6b پد کوچک‌تر را در صورت اثبات حلقهٔ مسی و ثبت برای بازبینی مجاز می‌داند. |
| ⁦V02⁩ | نسبت ابعاد و قطر میکروویا | ⁦ECSS-Q-ST-70-12 C Rev.1, 30 April 2025, 11.4.2a, f, h⁩ | ⁦(dielectric + foil) / drill at most 0.8; 0.175 mm recommended, 0.15 mm as reduced size⁩ | ⁦(td + tc) / d <= 0.8; should be >= 175 µm; reduced >= 150 µm⁩ | مطابق (متن خود استاندارد) |  |
| ⁦ZN05⁩ | بک‌دریل: طول باقی‌ماندهٔ طراحی | ⁦ECSS-Q-ST-70-12 C Rev.1, 30 April 2025, 12.9o⁩ | ⁦At least 0.15 mm by design at ±0.1 mm depth tolerance⁩ | ⁦>= 150 µm at ±100 µm, >= 100 µm at ±50 µm⁩ | مطابق (متن خود استاندارد) | حالت دوم (۱۰۰ میکرون با تلرانس عمق ±۵۰ میکرون) در قانون نیامده است. |
| ⁦ZN07⁩ | بک‌دریل: قطر مته و حریم صفحه | ⁦ECSS-Q-ST-70-12 C Rev.1, 30 April 2025, 12.9g, 12.9h⁩ | ⁦Second drill 0.2-0.25 mm larger; anti-pad = via + 0.75 mm⁩ | ⁦Backdrill = via + 250 µm; clearance in planes = via + 750 µm⁩ | مطابق (متن خود استاندارد) |  |
| ⁦DR04⁩ | کاهش بار ترانزیستور FET | ⁦ECSS-Q-ST-30-11 C Rev.2, 23 June 2021, 6.29.2, table 6-36⁩ | ⁦80 % of drain voltage, 75 % of gate voltage and drain current, 65 % of power, junction 110 °C or 40 °C below the rating⁩ | ⁦The same ratios⁩ | مطابق، ولی یک شرط جا افتاده (متن خود استاندارد) | جدول، ناحیهٔ امن رویداد تک‌ذره‌ای را هم (اگر کمتر باشد) شرط می‌کند و با دو شرط ۱۲۵ درجه را مجاز می‌داند. |
| ⁦DR06⁩ | کاهش بار مقاومت چیپ | ⁦ECSS-Q-ST-30-11 C Rev.2, 23 June 2021, 6.26.2.6, table 6-30⁩ | ⁦80 % voltage; 50 % power up to 85 °C case, falling to zero at 125 °C⁩ | ⁦The same figures, case temperature⁩ | مطابق (متن خود استاندارد) |  |
| ⁦DR07⁩ | کاهش بار کانکتور | ⁦ECSS-Q-ST-30-11 C Rev.2, 23 June 2021, 6.11.2, table 6-10⁩ | ⁦50 % current; 75 % of rated voltage or 25 % of the withstand test, whichever is lower; 30 °C below the rating⁩ | ⁦The same figures⁩ | مطابق (متن خود استاندارد) |  |
| ⁦QK04⁩ | کلاس‌های قطعه | ⁦ECSS-Q-ST-60 C Rev.4, 30 April 2025, clauses 4, 5 and 6⁩ | ⁦Classes 1 to 3⁩ | ⁦Class 1 in clause 4, class 2 in clause 5, class 3 in clause 6⁩ | مطابق (متن خود استاندارد) |  |
| ⁦trace_width⁩ | جریان مجاز ترک برای افزایش دمای معین | ⁦IPC-2152 August 2009, ECSS-Q-ST-70-12C Rev.1 annex D.1.1⁩ | ⁦Uses the chart fit of IPC-2221: 2 mm, 35 µm, 10 °C gives 3.95 A outside⁩ | ⁦The ECSS annex calls that fit superseded by IPC-2152; the IPC-2152 fit gives 3.11 A for the same track⁩ | نامطابق: روش منسوخ (متن خود استاندارد) | خود ماشین‌حساب هم آن را «قدیمی» می‌نامد. برای لایهٔ بیرونی ۲۷٪ خوش‌بینانه است و جریان لایهٔ داخلی را نصف می‌کند که IPC-2152 چنین نمی‌گوید. Pi PCB از IPC-2152 استفاده می‌کند. |
| ⁦QN10⁩ | معیار گازدهی مواد | ⁦ECSS-Q-ST-70-02 C⁩ | ⁦ECSS judges recovered mass loss instead of total mass loss⁩ |  | بررسی نشد (خوانده نشد) | متن این سند باز نشد. |
| ⁦ZF04⁩ | کمترین عرض شیار مؤثر در فاصلهٔ خزشی | ⁦IEC 60664-1 3.0, 2020, creepage measuring rules, dimension X⁩ | ⁦0.25, 1.0 and 1.5 mm for pollution degree 1, 2 and 3; one third of the clearance for short clearances⁩ | ⁦The same; the exception applies to clearances under 3 mm⁩ | مطابق (منبع عمومی دست‌دوم) |  |
| ⁦ZC05⁩ | ولتاژ ضربهٔ نامی در ۳۰۰ ولت فاز به نول | ⁦IEC 60664-1 3.0, 2020, rated impulse voltage table⁩ | ⁦2.5 kV in category II, 4 kV in category III⁩ | ⁦2 500 V and 4 000 V⁩ | مطابق (منبع عمومی دست‌دوم) |  |
| ⁦ZC07⁩ | فاصلهٔ هوایی بالاتر از ۲۰۰۰ متر | ⁦IEC 60664-1 3.0, 2020, altitude correction table⁩ | ⁦Factor 1.29 at 4000 m, 1.48 at 5000 m⁩ | ⁦1.14 at 3000 m, 1.29 at 4000 m, 1.48 at 5000 m⁩ | مطابق (منبع عمومی دست‌دوم) |  |
| ⁦QC01⁩ | سطوح حفاظت بیمار در ۲۵۰ ولت | ⁦IEC 60601-1 3rd edition, tables 6 and 12⁩ | ⁦One MOPP 4 mm, 2.5 mm, 1500 V; two MOPP 8 mm, 5 mm, 4000 V⁩ | ⁦The same figures⁩ | مطابق (منبع عمومی دست‌دوم) |  |
| ⁦ZG07⁩ | ضخامت پوشش محافظ | ⁦NASA-STD-8739.1 B Change 2, October 2021, table 10-1⁩ | ⁦25-127 µm acrylic, urethane, epoxy; 51-203 µm silicone; 13-51 µm paraxylylene⁩ | ⁦The same ranges⁩ | مطابق (منبع عمومی دست‌دوم) |  |
| ⁦ZP02⁩ | طلای سخت و نیکل روی کنتاکت لبه | ⁦IPC-6012 F, September 2023, table 3-3⁩ | ⁦0.8 µm gold for class 1 and 2, 1.25 µm for class 3, nickel 2.0-2.5 µm⁩ | ⁦0.8 and 1.25 µm; nickel 2.5 µm for class 2 and 3⁩ | مطابق (منبع عمومی دست‌دوم) |  |
| ⁦ZQ05⁩ | فرورفتگی و برآمدگی میکروویای پرشده با مس | ⁦IPC-6012 F, September 2023, table 3-14⁩ | ⁦50 µm dimple, 25 µm for holes up to 0.15 mm, 25 µm bump⁩ | ⁦The same limits⁩ | مطابق (منبع عمومی دست‌دوم) |  |
| ⁦YK02⁩ | شعاع خم فیبر تک‌مد | ⁦ITU-T G.657 August 2024, category tables⁩ | ⁦10 mm A1, 7.5 mm A2, 5 mm B3; G.652 tests 100 turns at 30 mm⁩ | ⁦The same radii and test⁩ | مطابق (منبع عمومی دست‌دوم) |  |
| ⁦YH04⁩ | افت کابل فیبر | ⁦ITU-T G.652 August 2024, table for G.652.D⁩ | ⁦0.40 dB/km at 1310-1625 nm, 0.30 dB/km at 1530-1565 nm⁩ | ⁦The same limits⁩ | مطابق (منبع عمومی دست‌دوم) |  |
| ⁦QR05⁩ | بازه‌های حلقهٔ جریان ۴ تا ۲۰ میلی‌آمپر | ⁦NAMUR NE 43 July 2021⁩ | ⁦Valid 3.8-20.5 mA; fault at or below 3.6 mA and at or above 21 mA⁩ | ⁦The same ranges⁩ | مطابق (منبع عمومی دست‌دوم) |  |
| ⁦QP04⁩ | آستانهٔ ورودی دیجیتال ۲۴ ولت | ⁦IEC 61131-2 4.0, August 2017, digital input types⁩ | ⁦Type 1 on from 15 V, types 2 and 3 from 11 V⁩ | ⁦The same voltages in the 2003 edition and in manufacturer notes⁩ | مطابق (منبع عمومی دست‌دوم) | مقایسه با ویرایش ۲۰۰۳ انجام شد، نه ویرایش ۴. |
| ⁦QF13⁩ | معیارهای سخت‌افزاری ASIL B و C و D | ⁦ISO 26262-5 2018, hardware architectural metrics⁩ | ⁦SPFM 90/97/99 %, LFM 60/80/90 %, PMHF 100/100/10 FIT⁩ | ⁦The same targets, given as guidance⁩ | مطابق (منبع عمومی دست‌دوم) |  |
| ⁦B17⁩ | ویرایش جاری اسناد IPC | ⁦IPC-2221 and twelve other documents, IPC revision table, read 28 December 2026⁩ | ⁦2221C, 2222B, 2223F, 6012F, A-600M, A-610J, J-STD-001J current; 2152, 2226A, 4761, 7351B no longer maintained; 7352 for land patterns⁩ | ⁦The same revisions and marks⁩ | مطابق (منبع عمومی دست‌دوم) | نسخهٔ ذخیره‌شدهٔ صفحهٔ ناشر خوانده شد. |

## ارجاع به سندهای قدیمی

این‌ها هنوز می‌توانند طبق قرارداد الزام‌آور باشند، ولی در طراحی جدید باید جایگزین یا دلیل استفاده ثبت شود.

| سند | وضعیت | جایگزین | جای استفاده (قانون یا راهنما) |
|---|---|---|---|
| ⁦IPC-2152⁩ | بدون نگه‌داری | ناشر جایگزینی معرفی نکرده است | ⁦B17, P12, 08⁩ |
| ⁦IPC-2226⁩ | بدون نگه‌داری | ناشر جایگزینی معرفی نکرده است | ⁦B17, 05, 26⁩ |
| ⁦IPC-4761⁩ | بدون نگه‌داری | ناشر جایگزینی معرفی نکرده است | ⁦B17, ZQ01, 03, 26⁩ |
| ⁦IPC-7351⁩ | بدون نگه‌داری | ⁦IPC-7352⁩ | ⁦B17, 03⁩ |
| ⁦IPC-D-356⁩ | بدون نگه‌داری | ناشر جایگزینی معرفی نکرده است | ⁦R07⁩ |
| ⁦IPC/JEDEC-9704⁩ | بدون نگه‌داری | ناشر جایگزینی معرفی نکرده است | ⁦JA07, JA08, JA09⁩ |
| ⁦IEC TR 62380⁩ | منسوخ | ⁦IEC 61709⁩ | ⁦QF13, QG15⁩ |
| ⁦IEC 60950-1⁩ | پس‌گرفته‌شده | ⁦IEC 62368-1⁩ | ⁦ZH03⁩ |

## مدرک از ویرایشی غیر از ویرایش جاری

| قانون | ویرایش استفاده‌شده | ویرایش جاری |
|---|---|---|
| ⁦QD01⁩ | ⁦IEC 60601-1-2:2014⁩ | ⁦4.1, September 2020⁩ |
| ⁦QE01⁩ | ⁦IEC 60601-1-2 edition 4⁩ | ⁦4.1, September 2020⁩ |
| ⁦QE02⁩ | ⁦IEC 60601-1-2:2014⁩ | ⁦4.1, September 2020⁩ |
| ⁦ZU11⁩ | ⁦IPC-7095A⁩ | ⁦E, September 2024⁩ |
| ⁦ZU11⁩ | ⁦IPC-A-610D⁩ | ⁦J, March 2024⁩ |
| ⁦ZV07⁩ | ⁦J-STD-020D⁩ | ⁦F, November 2022⁩ |

## ویرایش‌هایی که باید زود دوباره بررسی شوند

IEC پایان ثبات این ویرایش‌ها را سال ۲۰۲۶ اعلام کرده است؛ ممکن است ویرایش جدید نزدیک باشد.

| استاندارد | موضوع | ویرایش |
|---|---|---|
| ⁦CISPR 11⁩ | ⁦Industrial, scientific and medical emissions⁩ | ⁦7.0, February 2024⁩ |
| ⁦CISPR 25⁩ | ⁦Vehicle components emissions⁩ | ⁦5.0, December 2021⁩ |
| ⁦CISPR 32⁩ | ⁦Multimedia emissions⁩ | ⁦2.1, 2015 with amendment 1:2019⁩ |
| ⁦IEC 61000-4-39⁩ | ⁦Fields in close proximity⁩ | ⁦1.0, March 2017⁩ |
| ⁦IEC 61000-4-4⁩ | ⁦Fast transient bursts⁩ | ⁦3.0, April 2012⁩ |
| ⁦IEC 61010-1⁩ | ⁦Laboratory and control equipment⁩ | ⁦3.1, January 2017⁩ |
| ⁦IEC 61800-5-1⁩ | ⁦Power drive safety⁩ | ⁦3.0, August 2022⁩ |
| ⁦IEC 62133-2⁩ | ⁦Lithium cells and batteries⁩ | ⁦1.1, July 2021⁩ |
| ⁦IEC 62368-1⁩ | ⁦Audio, video and IT equipment⁩ | ⁦4.0, May 2023⁩ |

## پوشش به تفکیک گروه

| گروه | قانون | نام استاندارد در قانون یا مدرک | زیر یک استاندارد | دارای منبع | با بررسی خودکار | دارای عدد |
|---|---|---|---|---|---|---|
| برنامه‌ریزی | ۶ | ۱ | ۱ | ۲ | ۰ | ۰ |
| طراحی مدار و قطعه | ۱۴ | ۰ | ۱۴ | ۴ | ۳ | ۰ |
| چیدمان و مسیرکشی | ۵۷ | ۴ | ۵۲ | ۱۳ | ۳۱ | ۷ |
| توان و تغذیه | ۱۱۶ | ۲ | ۴۹ | ۶۰ | ۱۷ | ۹ |
| رابط‌ها | ۵۰ | ۴ | ۵۰ | ۱۸ | ۴ | ۵ |
| سخت‌افزار | ۵۶ | ۵ | ۴۰ | ۱۵ | ۱ | ۵ |
| تولید فایل و تحویل | ۲۵ | ۲ | ۱۵ | ۱۱ | ۱۳ | ۲ |
| آنالوگ | ۸۶ | ۰ | ۰ | ۴۵ | ۰ | ۱ |
| رادیوفرکانس | ۱۱۱ | ۱ | ۳۵ | ۸۰ | ۱ | ۷ |
| سیگنال سرعت‌بالا | ۸۰ | ۰ | ۴۰ | ۴۸ | ۱ | ۰ |
| چرخهٔ عمر | ۱۵۰ | ۲۴ | ۸۴ | ۹۹ | ۲ | ۳ |
| آزمون و تأیید | ۵۰ | ۶ | ۳۰ | ۲۹ | ۰ | ۰ |
| پزشکی | ۷۵ | ۱۱ | ۷۵ | ۱۱ | ۰ | ۱۶ |
| خودرو | ۷۵ | ۶ | ۷۵ | ۱۱ | ۰ | ۱۶ |
| هوافضا | ۷۵ | ۷ | ۳۲ | ۱۲ | ۰ | ۹ |
| صنعتی | ۱۰۵ | ۶ | ۱۰۵ | ۲۴ | ۰ | ۴۱ |
| بی‌سیم | ۱۵۰ | ۵ | ۷۵ | ۲۲ | ۰ | ۴۸ |
| نوری | ۹۰ | ۹ | ۹۰ | ۲۱ | ۰ | ۲۰ |
| مایکروویو | ۱۵۰ | ۰ | ۰ | ۲۷ | ۰ | ۴۳ |
| صوتی | ۹۰ | ۲ | ۳۰ | ۱۵ | ۰ | ۳۳ |
| عایق‌بندی | ۹۰ | ۱۵ | ۹۰ | ۱۷ | ۰ | ۱۸ |
| ساخت برد | ۱۵۰ | ۱۰ | ۷۶ | ۳۳ | ۰ | ۴۵ |
| مونتاژ و تولید | ۱۵۰ | ۱۱ | ۱۳۵ | ۲۶ | ۰ | ۳۰ |

## پشتوانهٔ حدهای عددی Pi PCB

| حد | کمیت | سند | محل | نوع دسترسی | بررسی |
|---|---|---|---|---|---|
| ⁦decoupling.distance⁩ | ⁦Supply pin to its nearest small capacitor⁩ | ⁦ST AN6279 (under 3 mm for its devices); Microchip layout guidance (0.25 inch, about 6 mm, of trace when vias are used), read 2026-12-28⁩ | ⁦general advice of both: as close to the pin as possible⁩ | منبع دست‌دوم | ⁦PWR-03⁩ |
| ⁦ecss.chip_track_ratio⁩ | ⁦Track width at a chip component's pad, share of the pad width⁩ | ⁦ECSS-Q-ST-70-12C Rev.1, 30 April 2025⁩ | ⁦14.3.4f (ECSS-Q-ST-70-12_1200336), p. 150⁩ | متن اصلی، رایگان | ⁦ASM-04⁩ |
| ⁦ecss.copper_balance⁩ | ⁦Partial copper planes are balanced⁩ | ⁦ECSS-Q-ST-70-12C Rev.1, 30 April 2025⁩ | ⁦7.6c (ECSS-Q-ST-70-12_1200410), p. 57⁩ | متن اصلی، رایگان | ⁦FAB-10⁩ |
| ⁦ecss.edge_components⁩ | ⁦Strip without components along the edges for the conveyor⁩ | ⁦ECSS-Q-ST-70-12C Rev.1, 30 April 2025⁩ | ⁦14.3.2c (ECSS-Q-ST-70-12_1200508), p. 146⁩ | متن اصلی، رایگان | ⁦ASM-03⁩ |
| ⁦ecss.fanout_symmetric⁩ | ⁦Fan-out of surface-mount pads is symmetric⁩ | ⁦ECSS-Q-ST-70-12C Rev.1, 30 April 2025⁩ | ⁦14.3.4c (ECSS-Q-ST-70-12_1200513), p. 150⁩ | متن اصلی، رایگان | ⁦ASM-04⁩ |
| ⁦ecss.parallel_tracks⁩ | ⁦Tracks closer than this heat as one conductor⁩ | ⁦ECSS-Q-ST-70-12C Rev.1, 30 April 2025⁩ | ⁦13.6.3g (ECSS-Q-ST-70-12_1200247), p. 114⁩ | متن اصلی، رایگان | ⁦calculator⁩ |
| ⁦ecss.screw_track⁩ | ⁦Track to screw⁩ | ⁦ECSS-Q-ST-70-12C Rev.1, 30 April 2025⁩ | ⁦table 14-1, dimension A5 (ECSS-Q-ST-70-12_1200321), p. 145⁩ | متن اصلی، رایگان | ⁦ASM-07⁩ |
| ⁦ecss.short_way⁩ | ⁦Current rating of a via that joins a copper plane, and of a track under 2 mm between wider copper⁩ | ⁦ECSS-Q-ST-70-12C Rev.1, 30 April 2025⁩ | ⁦13.6.4.2c and d (ECSS-Q-ST-70-12_1200470 and _1200471), p. 115. The clause names a track from a via to a plane; this project applies it to any neck of that length between wider copper, because the heat leaves through the ends⁩ | متن اصلی، رایگان | ⁦PWR-01, PWR-02⁩ |
| ⁦ecss.temperature_rise⁩ | ⁦Temperature rise of a track over the laminate⁩ | ⁦ECSS-Q-ST-70-12C Rev.1, 30 April 2025⁩ | ⁦13.6.2a-b (ECSS-Q-ST-70-12_1200240 and _1200467), p. 112⁩ | متن اصلی، رایگان | ⁦PWR-01⁩ |
| ⁦ecss.thermal_relief⁩ | ⁦Thermal relief between component holes and planes⁩ | ⁦ECSS-Q-ST-70-12C Rev.1, 30 April 2025⁩ | ⁦14.3.3j (ECSS-Q-ST-70-12_1200331), p. 148⁩ | متن اصلی، رایگان | ⁦ASM-01⁩ |
| ⁦ecss.via_as_track⁩ | ⁦A via is rated as a track with the same copper cross-section⁩ | ⁦ECSS-Q-ST-70-12C Rev.1, 30 April 2025⁩ | ⁦13.6.3f, after IPC-2152 A.3.4 (ECSS-Q-ST-70-12_1200246), p. 114⁩ | متن اصلی، رایگان | ⁦PWR-02⁩ |
| ⁦espressif.antenna⁩ | ⁦Free space around a module's printed antenna⁩ | ⁦Espressif, ESP32 Hardware Design Guidelines, PCB layout, read 2026-12-28⁩ | ⁦at least 15 mm in all directions; antenna at or beyond the board edge⁩ | متن اصلی، رایگان | ⁦EMC-03⁩ |
| ⁦fiducials⁩ | ⁦Global fiducials per populated side⁩ | ⁦Fiducial guidance after IPC-7351 and SMEMA, read 2026-12-28⁩ | ⁦two required, three preferred, 1.0 mm dot; JLCPCB asks for 1 mm dots on panel rails⁩ | منبع دست‌دوم | ⁦ASM-02⁩ |
| ⁦iec60664.creepage⁩ | ⁦Smallest creepage distance by working voltage (RMS)⁩ | ⁦IEC 60664-1 creepage table, current edition 3.0 (2020); table read from a manufacturer's guide⁩ | ⁦Weidmueller, Measurement of clearance and creepage distances, table 4. Its 63 V row prints 0,63 for 0,063; corrected here from the neighbouring rows.⁩ | منبع دست‌دوم | ⁦PWR-04⁩ |
| ⁦ipc2152.fit⁩ | ⁦Track current for a temperature rise in still air⁩ | ⁦KiCad PCB Calculator, track width formula (Brooks and Adam fit to IPC-2152), master, read 2026-12-28⁩ | ⁦tracks_width_versus_current_formula.md⁩ | منبع دست‌دوم | ⁦PWR-01, PWR-02⁩ |
| ⁦ipc2152.vacuum⁩ | ⁦Track current for a temperature rise in vacuum or without convection⁩ | ⁦ECSS-Q-ST-70-12C Rev.1, 30 April 2025⁩ | ⁦annex D.2, fit of IPC-2152 figure 5-14; checked against example D.1.3, p. 184⁩ | متن اصلی، رایگان | ⁦PWR-01⁩ |
| ⁦ipc2221.current⁩ | ⁦Track current, superseded chart fit⁩ | ⁦IPC-2221A chart fit, superseded by IPC-2152⁩ | ⁦ECSS-Q-ST-70-12C Rev.1 annex D.1.1 calls it superseded, p. 182⁩ | منبع دست‌دوم | ⁦calculator⁩ |
| ⁦ipc2221c.spacing⁩ | ⁦Conductor spacing by voltage (DC or AC peak)⁩ | ⁦IPC-2221C, table 6-1, December 2023⁩ | ⁦as entered in KiCad's calculator, panel_electrical_spacing_ipc2221.cpp⁩ | منبع دست‌دوم | ⁦PWR-04⁩ |
| ⁦pair.skew⁩ | ⁦Length difference inside a differential pair⁩ | ⁦TI SPRAAR7 (device tables, Rev. H) and Intel High Speed USB Platform Design Guidelines, read 2026-12-28⁩ | ⁦per interface, see 'basis'⁩ | منبع دست‌دوم | ⁦SIG-01⁩ |
| ⁦st.crystal⁩ | ⁦Crystal close to the oscillator pins, no foreign signals near it⁩ | ⁦ST AN2867, oscillator design guide, read 2026-12-28⁩ | ⁦PCB design guidelines: as close as possible, other signals away. The 10 mm figure is an engineering value of this project⁩ | منبع دست‌دوم | ⁦SIG-05⁩ |
| ⁦ti.esd_placement⁩ | ⁦Protection sits at the connector, before the protected part⁩ | ⁦TI SLVA680A, ESD Protection Layout Guide, Rev. A⁩ | ⁦section 2: TVS close to the source, no unprotected routing or vias in between⁩ | متن اصلی، رایگان | ⁦EMC-01⁩ |
| ⁦ti.high_speed_keepout⁩ | ⁦High-speed pair to any other signal, and to a clock or periodic signal⁩ | ⁦TI SPRAAR7J, High-Speed Interface Layout Guidelines, Rev. J⁩ | ⁦section 3.1: 30 mils, 50 mils next to a clock⁩ | متن اصلی، رایگان | ⁦SIG-06⁩ |
| ⁦ti.plane_reference⁩ | ⁦High-speed signals run over a solid ground plane, not across a split or void⁩ | ⁦TI SPRAAR7J, High-Speed Interface Layout Guidelines, Rev. J⁩ | ⁦section 2.4⁩ | متن اصلی، رایگان | ⁦SIG-03⁩ |
| ⁦ti.return_via⁩ | ⁦Ground stitching via to signal transition via, centre to centre⁩ | ⁦TI SPRAAR7J, High-Speed Interface Layout Guidelines, Rev. J⁩ | ⁦section 2.4, figure 2-11: within 200 mils, closer is better⁩ | متن اصلی، رایگان | ⁦SIG-04⁩ |
| ⁦ti.thermal_vias⁩ | ⁦Thermal vias under an exposed pad⁩ | ⁦TI SLUA271C, QFN and SON PCB Attachment, Rev. C⁩ | ⁦section 3: pitch about 1.0 mm, 0.3 mm drill as a starting point⁩ | متن اصلی، رایگان | ⁦PWR-06⁩ |

## محدودیت‌ها

- بیشتر استانداردهای IPC، IEC و ISO فروشی‌اند و متنشان باز نشد؛ برای آن‌ها فقط ویرایش، وضعیت و منبع عمومی دست‌دوم ثبت شده است.
- وضعیت ویرایش‌ها از صفحهٔ مجموعه با تاریخ ⁦27 December 2026⁩ آمده است؛ برای IPC با نسخهٔ ذخیره‌شدهٔ جدول ناشر هم مقایسه شد.
- «مطابق» یعنی عدد یا شرطِ گفته‌شده همان عدد استاندارد است، نه اینکه برد شما با آن استاندارد انطباق دارد.
- ECSS برای تجهیزات فضایی نوشته شده و برای برد تجاری الزام‌آور نیست؛ اینجا به‌عنوان مرجع سخت‌گیرانه‌ای که رایگان و کامل است استفاده شده.

</div>
