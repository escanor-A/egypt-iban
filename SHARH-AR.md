# شرح `egypt-iban` سطر بسطر

الملف كله `iban.py`، وبيشتغل على `python3` العادي من غير أي package خارجي.

## الفكرة قبل الكود

رقم الحساب الدولي (IBAN) فيه حاجتين في نصه: الحروف `EG` وبعدهم رقمين مش عشوائيين، دول **check digits** متحسوبين من باقي الرقم. أي bank بيقدر يتأكد منهم إن الرقم مش مكتوب غلط قبل ما الفلوس تتحرك. الأداة دي بتعمل نفس الحساب، بس على جهازه، قبل ما يبعت الرقم لحد.

## الثوابت

```python
LENGTH = 29
BANK = 4
BRANCH = 4
ACCOUNT = 17
```

- `LENGTH = 29`: طول الـ IBAN المصري بالحروف. الرقم اللي مش 29 حرف مرفوض من أول لحظة.
- `BANK` و`BRANCH` و`ACCOUNT`: تقسيمة الـ BBAN (الجزء اللي بعد `EG` والـ check digits): 4 أرقام كود بنك، 4 كود فرع، 17 رقم حساب. مجموعهم 25، و`2 + 2 + 25 = 29`.

```python
ARABIC_INDIC = "٠١٢٣٤٥٦٧٨٩"
EXTENDED_ARABIC_INDIC = "۰۱۲۳۴۵۶۷۸۹"
```

- سلسلتين من الأرقام العربية: الأولى المستخدمة في مصر والخليج، والتانية المستخدمة في إيران وباكستان. الأرقام دي مش نفس الـ ASCII، فأي مقارنة من غير تحويل هتفشل.

## `clean` — توحيد الكتابة

```python
def clean(raw):
    text = raw.strip()
    for index, digit in enumerate(ARABIC_INDIC):
        text = text.replace(digit, str(index))
```

- `strip()` بيشيل المسافات والأسطر اللي في الأول والآخر.
- الـ loop بيمشي على كل رقم عربي وبيستبدله بمكافئه اللاتيني: `٠` تبقى `0` وهكذا. `enumerate` بتدينا الموضع، والموضع هو نفسه قيمة الرقم، فمش محتاجين dictionary.

```python
    for junk in (" ", "\u00a0", "-", "\u2010", "\u2011", "."):
        text = text.replace(junk, "")
    return text.upper()
```

- الـ tuple دي فيها كل حاجة الناس بتفصل بيها الأرقام: مسافة عادية، مسافة غير قابلة للكسر (`\u00a0`)، شرطة عادية، شرطتين طباعيتين مختلفتين، ونقطة. كلهم بيتشالوا.
- `upper()` بيحوّل `eg` لـ `EG`، عشان اللي بيكتب صغير ميتظلمش.

## `mod97` — قلب الموضوع

```python
def mod97(text):
    moved = text[4:] + text[:4]
```

- قاعدة ISO 7064: أول 4 حروف (`EG` + الرقمين) بيتنقلوا آخر الرقم. `text[4:]` الباقي، و`text[:4]` الأول، والجمع ده هو الـ rotation.

```python
    number = "".join(str(int(character, 36)) for character in moved)
    return int(number) % 97
```

- `int(character, 36)` بيقرأ الحرف كرقم في نظام الـ base 36: `A` = 10 لحد `Z` = 35، والأرقام اللاتينية بترجع نفسها. ده اللي بيحوّل الحروف لأرقام من غير `if`.
- `"".join(...)` بتجمع الأرقام في سلسلة واحدة طويلة، و`int()` بيقراها كرقم واحد كبير. بايثون بتشيل الأرقام الكبيرة من غير مشاكل، فمش محتاجين نقسمها لـ chunks زي ما اللغات التانية بتعمل.
- `% 97` الباقي. لو الرقم سليم الباقي = 1.

## `check_digits` — الرقمين اللي المفروض يكونوا موجودين

```python
def check_digits(bban):
    return "%02d" % (98 - mod97("EG00" + bban))
```

- بنحط `00` مكان الـ check digits وبعدين نحسب الباقي. القاعدة بتقول: `check = 98 - remainder`. لو الباقي 18، الـ check = 80.
- `"%02d"` بتضمن رقمين: لو الناتج 5 بتطبع `05` مش `5`، عشان الطول يفضل 29.

## `split` — تفكيك الرقم

```python
def split(iban):
    body = iban[4:]
    return {
        "bank": body[:BANK],
        "branch": body[BANK:BANK + BRANCH],
        "account": body[BANK + BRANCH:],
    }
```

- `body` هو كل حاجة بعد `EG` والرقمين.
- الـ slicing بمقاطع: أول 4، الـ 4 اللي بعدهم، والباقي. الـ dict بترجع الأجزاء بأسماء مفهومة بدل أرقام مواضع.

## `validate` — القرار والسبب

```python
def validate(raw):
    iban = clean(raw)
    if not iban:
        return False, ["empty"], None
```

- بترجع 3 حاجات: `ok` (True/False)، لستة أسباب، والأجزاء لو الرقم سليم. الـ tuple دي هي الـ return contract بتاع الدالة.
- الإدخال الفاضي بيتعامل معاه قبل أي حساب، عشان `mod97` على سلسلة فاضية هيرمي exception.

```python
    problems = []
    if len(iban) != LENGTH:
        problems.append("length is %d characters, an Egyptian IBAN has %d" % (len(iban), LENGTH))
```

- بنجمع كل المشاكل بدل ما نوقف عند أول واحدة. اللي بيستخدم الأداة محتاج يعرف كل اللي غلط مرة واحدة.

```python
    if not iban[:2].isalpha():
        problems.append(...)
    elif iban[:2] != "EG":
        problems.append("country code is %s, not EG" % iban[:2])
```

- `elif` هنا مقصودة: لو أول حرفين مش حروف أصلاً، مش منطقي نقول "البلد غلط". بنقول السبب الحقيقي.

```python
    if len(iban) > 4 and not iban[4:].isdigit():
        problems.append("everything after the check digits must be digits")
```

- الشرط `len(iban) > 4` بيمنع فحص جزء مش موجود. `isdigit()` بترجع False لو فيه أي حرف أو رمز.

```python
    if problems:
        return False, problems, None

    remainder = mod97(iban)
    if remainder != 1:
        return False, ["check digits fail: mod 97 is %d, it must be 1" % remainder], split(iban)
    return True, [], split(iban)
```

- لو فيه مشاكل في الشكل، مش بنحسب الـ checksum أصلاً: الناتج هيكون بلا معنى.
- في حالة الـ checksum الغلط بنرجع الأجزاء برضه، عشان اللي بيشوف الخطأ يعرف هو بيخص أي bank وفرع.
- الحالة الناجحة بترجع لستة فاضية، مش `None`، فاللي بيستخدم الدالة يقدر يطبعها على طول.

## `build` — الاتجاه العكسي

```python
def build(bank, branch, account):
    parts = (("bank", bank, BANK), ("branch", branch, BRANCH), ("account", account, ACCOUNT))
    for label, value, size in parts:
        if len(value) != size or not value.isdigit():
            raise ValueError("%s must be %d digits, got %r" % (label, size, value))
```

- نفس التحقق بيتكرر على 3 أجزاء، فبدل 3 `if` متشابهين، بنلف على tuple فيها الاسم والطول.
- `raise ValueError` مش `print`: الدالة دي library، واللي بيناديها هو اللي يقرر يعرض إيه.

```python
    bban = bank + branch + account
    return "EG" + check_digits(bban) + bban
```

- بنبني الـ BBAN، وبعدين `EG` + الرقمين المحسوبين + الـ BBAN. مفيش خطوة زيادة.

## `describe` — الكلام اللي بيتقرأ

```python
    ok, problems, parts = validate(raw)
    lines = [clean(raw) or "(empty)"]
```

- `clean(raw) or "(empty)"` بتستخدم إن السلسلة الفاضية بتتعامل كـ False في بايثون، فبتطبع علامة بدل سطر فاضي.

```python
    if ok:
        lines.append("  ok: 29 characters, country EG, check digits pass")
        lines.append("  bank %s  branch %s  account %s" % (...))
    else:
        for problem in problems:
            lines.append("  not ok: " + problem)
```

- الـ output مقصود إنه يبان مقروء في terminal: سطر للرقم، وسطرين تحته. المسافتين في الأول عشان الإزاحة تحت الرقم.

## `from_csv` — الشيت كله مرة واحدة

```python
    with open(path, newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
```

- `encoding="utf-8-sig"` بتشيل الـ BOM اللي Excel بيحطه، وإلا أول column name هيبقى فيه حرف مخفي.
- `newline=""` شرط مكتبة `csv` في بايثون، من غيرها الأسطر بتتقسم غلط.
- `DictReader` بيقرا كل سطر كـ dict بمفاتيح من أول سطر، فبندور على العمود بالاسم مش بالموضع.

```python
    for number, row in enumerate(rows, start=2):
```

- `start=2` عشان رقم السطر في الـ CSV يطابق رقم السطر في Excel: السطر الأول هو الـ header.

```python
    print("%d rows, %d invalid" % (len(rows), failures))
    return failures
```

- بترجع عدد الغلط، والـ `main` بيحوّله لـ exit code، فأي script بيستخدم الأداة يعرف من غير ما يقرا الكلام.

## `main` — الواجهة

```python
    parser.add_argument("iban", nargs="*", ...)
    parser.add_argument("--csv", ...)
    parser.add_argument("--build", nargs=3, metavar=("BANK", "BRANCH", "ACCOUNT"), ...)
```

- `nargs="*"` بتخلي عدد الأرقام اللي بتدخلها مفتوح: واحد أو عشرة.
- `nargs=3` مع `metavar` بتخلي `--build 0002 0001 567...` تقرا كـ 3 قيم بأسماء واضحة في الـ help.

```python
    if args.build:
        print(build(*args.build))
        return 0
```

- `*args.build` بتفرد الـ list لـ 3 arguments. الترتيب اللي المستخدم كتبه هو اللي بيوصل للدالة.

```python
    if args.csv:
        return 1 if from_csv(args.csv, args.column) else 0
```

- سطر واحد بيحول العدد لـ exit code: صفر لو مفيش غلط، 1 لو فيه. `sys.exit(main())` في الآخر بتنقل الرقم ده للـ shell.

## الـ tests

`test_iban.py` بيختبر من غير إنترنت، وكل test بيسأل سؤال واحد:

- الرقم المنشور في الـ register بيعدي.
- نفس الرقم بمسافات، بشرطات، بحروف صغيرة، وبأرقام عربية — كله بيعدي بعد الـ `clean`.
- رقم ناقص حرف، بلد تانية، حرف في مكان رقم، إدخال فاضي — كلهم بيترفضوا بسبب واضح.
- رقم واحد متغير، ورقمين متجاورين متبدلين — الاتنين بيقعوا في الـ checksum.
- `build` على أجزاء الرقم المنشور بيرجع نفس الرقم المنشور بالظبط، وده أقوى test في الملف لأنه بيختبر الحساب في الاتجاهين.

## الفقرة اللي تقولها بصوت عالي

> رقم الحساب الدولي فيه رقمين محسوبين من باقي الرقم، مهمتهم إنهم يمسكوا الغلطة قبل ما الفلوس تتحرك، لكن محدش بيحسبهم بإيده. والأسوأ إن الرقم المصري بيتكتب بأربع طرق: بمسافات، بشرطات، بأرقام عربية لما يتنسخ من مستند، أو بأرقام لاتينية. الأداة دي بتوحّد الكتابة، وتتحقق من الطول والبلد والـ checksum، وتقول سبب الرفض بالكلام، وتفكك الرقم لكود بنك وفرع وحساب، وتبني الرقم من الأجزاء لو معاك بيانات الحساب بس. وبتقول صريح إنها بتتحقق من الكتابة مش من وجود الحساب.
