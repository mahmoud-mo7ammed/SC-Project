"""Build docs/CryptoLab_Explained_AR.pdf: an Arabic walkthrough of the whole project.

Every code block is read from the real source files (with the real line
numbers), and the Arabic explanation is printed under it. Re-run after any
code change so the PDF stays in sync:

    .venv\\Scripts\\python.exe tools\\build_explainer_ar.py
"""

import ast
import html
import re
import subprocess
from pathlib import Path

from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import PythonLexer

ROOT = Path(__file__).resolve().parents[1]
OUT_HTML = ROOT / "docs" / "CryptoLab_Explained_AR.html"
OUT_PDF = ROOT / "docs" / "CryptoLab_Explained_AR.pdf"
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"


# ============================================================ helpers
def inline(text: str) -> str:
    t = html.escape(text)
    t = re.sub(r"`([^`]+)`", r'<code dir="ltr">\1</code>', t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", t)
    return t


ITEM_RE = re.compile(r"^(- |\d+\. )")


def _list_html(lines: list[str]) -> str:
    """Top-level '- ' / '1. ' items, indented sub-items, indented continuation lines."""
    tag = "ul" if lines[0].startswith("- ") else "ol"
    items = []   # [text, sub_tag, [sub texts]]
    for l in lines:
        s = l.strip()
        indented = l[:1] == " "
        if not indented and ITEM_RE.match(l):
            items.append([ITEM_RE.sub("", l), None, []])
        elif indented and ITEM_RE.match(s):
            it = items[-1]
            it[1] = it[1] or ("ul" if s.startswith("- ") else "ol")
            it[2].append(ITEM_RE.sub("", s))
        elif items[-1][2]:
            items[-1][2][-1] += "\n" + s
        else:
            items[-1][0] += "\n" + s
    out = []
    for text, sub_tag, subs in items:
        li = inline(text).replace("\n", "<br>")
        if subs:
            li += f"<{sub_tag}>" + "".join(f"<li>{inline(x).replace(chr(10), '<br>')}</li>" for x in subs) \
                  + f"</{sub_tag}>"
        out.append(f"<li>{li}</li>")
    return f"<{tag}>{''.join(out)}</{tag}>"


def md(text: str) -> str:
    out = []
    fences: list[str] = []

    def stash(m):
        fences.append(m.group(1))
        return f"\n\n@@PRE{len(fences) - 1}@@\n\n"

    text = re.sub(r"```[^\n]*\n(.*?)\n```", stash, text, flags=re.S)
    for block in text.strip().split("\n\n"):
        b = block.strip("\n")
        if not b.strip():
            continue
        lines = b.split("\n")
        first_item = next((i for i, l in enumerate(lines) if ITEM_RE.match(l)), None)
        if re.fullmatch(r"@@PRE(\d+)@@", b.strip()):
            body = fences[int(b.strip()[5:-2])]
            out.append(f'<pre class="plain" dir="ltr">{html.escape(body)}</pre>')
        elif b.startswith("<"):
            out.append(b)
        elif b.startswith("```"):
            body = "\n".join(lines[1:-1] if lines[-1].startswith("```") else lines[1:])
            out.append(f'<pre class="plain" dir="ltr">{html.escape(body)}</pre>')
        elif first_item is not None and not lines[0].startswith(("> ", "? ")):
            if first_item:
                out.append("<p>" + "<br>".join(inline(l) for l in lines[:first_item]) + "</p>")
            out.append(_list_html(lines[first_item:]))
        elif lines[0].startswith("> "):
            out.append('<div class="tip">' + "<br>".join(inline(l[2:] if l.startswith("> ") else l)
                                                          for l in lines) + "</div>")
        elif lines[0].startswith("? "):
            q = inline(lines[0][2:])
            a = "<br>".join(inline(l) for l in lines[1:])
            out.append(f'<div class="qa"><div class="q">س: {q}</div><div class="a">{a}</div></div>')
        else:
            out.append("<p>" + "<br>".join(inline(l) for l in lines) + "</p>")
    return "\n".join(out)


_cache: dict[str, tuple[list[str], ast.Module]] = {}


def _load(path: str):
    if path not in _cache:
        src = (ROOT / path).read_text(encoding="utf-8")
        _cache[path] = (src.splitlines(), ast.parse(src))
    return _cache[path]


def _find(tree, dotted: str):
    nodes = tree.body
    found = None
    for part in dotted.split("."):
        found = None
        for n in nodes:
            names = []
            if isinstance(n, (ast.FunctionDef, ast.ClassDef, ast.AsyncFunctionDef)):
                names = [n.name]
            elif isinstance(n, ast.Assign):
                names = [t.id for t in n.targets if isinstance(t, ast.Name)]
            elif isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name):
                names = [n.target.id]
            if part in names:
                found = n
                break
        if found is None:
            raise KeyError(f"{dotted} not found")
        nodes = getattr(found, "body", [])
    return found


def segment(path: str, what):
    """what = None (whole file) | "name" | "Class.method" | ("from text", n_lines)."""
    lines, tree = _load(path)
    if what is None:
        return 1, lines
    if isinstance(what, tuple):
        start_text, count = what
        idx = next(i for i, l in enumerate(lines) if l.startswith(start_text))
        return idx + 1, lines[idx:idx + count]
    node = _find(tree, what)
    start = min([node.lineno] + [d.lineno for d in getattr(node, "decorator_list", [])])
    raw = lines[start - 1:node.end_lineno]
    indent = min(len(l) - len(l.lstrip()) for l in raw if l.strip())
    return start, [l[indent:] for l in raw]


FORMATTER_CSS = HtmlFormatter(style="friendly").get_style_defs(".hl")


def code_html(path: str, what) -> str:
    start, lines = segment(path, what)
    fmt = HtmlFormatter(style="friendly", linenos="inline", linenostart=start, cssclass="hl", wrapcode=True)
    out = highlight("\n".join(lines), PythonLexer(), fmt)
    return re.sub(r"\n(</span>)?</code></pre>", r"\1</code></pre>", out)


PARTS: list[tuple[str, str, list]] = []   # (title, intro, units)


def part(title, intro=""):
    PARTS.append((title, intro, []))


def unit(path, whats, text, label=None):
    if not isinstance(whats, list):
        whats = [whats]
    PARTS[-1][2].append((path, whats, text, label))


# ============================================================ content
part("كيف تستخدم الملف ده", """
الملف ده بيشرح المشروع كله من الأول للآخر. في كل جزء هتلاقي **الكود الحقيقي** من ملفات المشروع (بنفس أرقام السطور اللي في الملف، فتقدر تفتحه في VS Code وتلاقيه)، و**تحته الشرح**.

طريقة المذاكرة المقترحة:
1. اقرا الجزء الأول (هيكل المشروع) كويس، لأنه بيوضح إزاي كل حاجة مربوطة ببعض.
2. كل واحد يركز على الجزء اللي هيشرحه في العرض، وبعدين يقرا الباقي.
3. افتح البرنامج (`run.bat`) وجرّب الزرار اللي بتقرا عنه وانت بتقرا.
4. في الآخر هتلاقي **أسئلة متوقعة** و**تعديلات ممكن الدكتور يطلبها قدامك** بخطوات التنفيذ.

> القاعدة الذهبية في الشرح: قول **الفكرة** الأول (بالكلام)، وبعدين **فين في الكود**، وبعدين **ورّيها في البرنامج**.
""")

# ------------------------------------------------------------------ structure
part("الجزء 1: هيكل المشروع وإزاي بيشتغل", """
البرنامج مكتوب بـ **Python**، والواجهة بـ **Tkinter** (مكتبة الواجهات اللي جاية مع Python). المكتبات الخارجية تلاتة بس:
- `pycryptodome`: للتشفير الحديث (DES و AES و RSA).
- `pyotp`: لأكواد الـ OTP.
- `pytest`: للاختبارات.

```
SC-Project/
  main.py                  نقطة البداية
  run.bat                  تشغيل بدبل كليك على ويندوز
  cryptolab/
    utils.py               دوال مساعدة (hex، قلب bit)
    content.py             نصوص الشرح اللي في تبويب Theory
    selftest.py            19 اختبار سريع من شاشة Home
    classical/             Caesar, Mono, Playfair, Transposition (يدوي من غير مكتبات)
    modern/                DES, AES-GCM, RSA, Hybrid, SHA/HMAC, OTP
    gui/                   الواجهة: صفحة لكل خوارزمية
  tests/                   101 اختبار pytest
  tools/                   سكريبتات الصور والتقرير
  docs/                    التقرير والصور ونتايج الاختبارات
```

**أهم فكرة في التصميم:** كود التشفير (في `classical/` و`modern/`) **منفصل تمامًا** عن الواجهة (`gui/`). يعني دوال التشفير مبتعرفش حاجة عن الشاشة، وبالتالي:
- نقدر نختبرها لوحدها بـ pytest.
- الواجهة بس بتاخد الـ input من المستخدم، تنادي الدالة، وتعرض النتيجة.

تسلسل التشغيل:
```
main.py  ->  gui/app.py (CryptoLabApp)  ->  صفحة مثلاً CaesarPage (gui/pages_classical.py)
                                              -> تنادي caesar.encrypt() من classical/caesar.py
                                              -> تعرض النتيجة في OutputPanel
```
""")

unit("main.py", None, """
ده أول ملف بيشتغل.
- لو كتبت `python main.py --selftest` (أو `run.bat --selftest`) بيشغّل الـ self-test في الـ terminal من غير واجهة، ويطبع PASS/FAIL لكل اختبار. الـ `sys.exit(0 ...)` بترجع 0 لو كله نجح و1 لو فيه فشل.
- غير كده بيستدعي `main()` من `cryptolab/gui/app.py` اللي بتفتح الواجهة.
- الـ import جوه الـ if عشان وضع الـ selftest ميحتاجش يحمّل الواجهة أصلاً.
- `if __name__ == "__main__":` معناها: الكود ده يشتغل بس لو الملف اتشغل مباشرة، مش لو حد عمله import.
""")

unit("cryptolab/utils.py", ["to_hex", "from_hex", "flip_bit"], """
دوال مساعدة بتستخدمها الصفحات الحديثة:
- **`to_hex`**: بتحوّل bytes لنص hex كابيتال عشان نعرضه (البايتات نفسها مش مقروءة). `group` بتحط مسافة كل كام byte عشان القراءة.
- **`from_hex`**: العكس، بتاخد hex كتبه المستخدم وتحوّله bytes. بتشيل المسافات و`0x`، ولو فيه حرف غلط أو الطول مش مظبوط بترمي `ValueError` برسالة واضحة. الرسالة دي هي اللي بتظهر في البرنامج كسطر FAIL أحمر بدل ما البرنامج يقفل.
- **`flip_bit`**: بتقلب bit واحد في البيانات (XOR مع `1 << bit`). بنستخدمها عشان **نمثّل مهاجم** عدّل في الـ ciphertext، في اختبارات AES-GCM و Hybrid.
""")

unit("cryptolab/classical/common.py", ["ALPHABET", "letters_only", "letter_frequencies"], """
- `ALPHABET` = الحروف من A لـ Z.
- **`letters_only`** = الـ **normalization**: بتكبّر الحروف وبتشيل أي حاجة مش حرف إنجليزي (مسافات، أرقام، علامات). بنستخدمها في Playfair و Transposition لأنهم بيشتغلوا على الحروف بس.
- **`letter_frequencies`**: بتعد كل حرف اتكرر كام مرة وبترتبهم من الأكتر للأقل. دي اللي بتعمل **frequency analysis** في صفحة Monoalphabetic.
""")

# ------------------------------------------------------------------ Caesar
part("الجزء 2: Caesar cipher", """
**الفكرة:** كل حرف بيتزق عدد ثابت من الخطوات k في الأبجدية. مثلاً k=3: A→D، B→E، Z→C.
```
تشفير:     C = (P + k) mod 26
فك تشفير:  P = (C - k) mod 26
```
الـ `mod 26` معناها: لو عدّينا Z نرجع للأول.
""")

unit("cryptolab/classical/caesar.py", ["parse_key", "_shift_char"], """
- **`parse_key`**: بتحوّل المفتاح لرقم صحيح. لو المستخدم كتب حروف (مثلاً "abc") بترمي `ValueError`، والبرنامج يعرضها كرسالة خطأ.
  بعدين `% 26`، فلو كتبت 29 تبقى 3، ولو كتبت -3 تبقى 23 (في Python، `-3 % 26 = 23`).
- **`_shift_char`**: بتزق حرف واحد:
  - `ord(ch) - ord("A")` بتحوّل الحرف لرقم من 0 لـ 25 (A=0, B=1, ...).
  - نزود الـ shift، وناخد `% 26`، ونرجّعه حرف بـ `chr(... + ord("A"))`.
  - فيه فرع للحروف الكابيتال وفرع للصغيرة، فحجم الحرف بيفضل زي ما هو.
  - أي حاجة مش حرف (مسافة، رقم، !) بترجع زي ما هي. **عشان كده Caesar مش محتاج padding ولا normalization.**
""")

unit("cryptolab/classical/caesar.py", ["encrypt", "decrypt", "brute_force"], """
- **`encrypt`**: بتعدّي على كل حرف وتزقه **+k**.
- **`decrypt`**: نفس الكلام بس **-k**.
- **`brute_force`**: بتجرب الـ 26 مفتاح كلهم. دي **نقطة ضعف Caesar**: فيه 25 مفتاح مفيد بس، فالمهاجم بيجربهم كلهم في جزء من الثانية. في البرنامج زرار "Brute-force attack" بيعرض الـ 26 احتمال والصح بيبقى ملوّن أخضر.

? ليه Caesar مش آمن؟
عدد المفاتيح صغير جدًا (brute force)، ونسب تكرار الحروف بتفضل زي ما هي، وطول الكلمات والمسافات باين.
""")

# ------------------------------------------------------------------ Mono
part("الجزء 3: Monoalphabetic substitution", """
**الفكرة:** المفتاح هو ترتيب جديد للـ 26 حرف. الحرف رقم i في الأبجدية بيتبدل بالحرف رقم i في المفتاح.
```
Alphabet: ABCDEFGHIJKLMNOPQRSTUVWXYZ
Key:      QWERTYUIOPASDFGHJKLZXCVBNM      A->Q, B->W, C->E ...
```
""")

unit("cryptolab/classical/monoalphabetic.py", ["validate_key", "key_from_keyword", "random_key"], """
- **`validate_key`**: بتتأكد إن المفتاح فيه 26 حرف وكل حرف موجود **مرة واحدة**. الشرط `set(k) != set(ALPHABET)` معناه إن مجموعة الحروف لازم تساوي الأبجدية بالظبط. لو ناقص حروف، الرسالة بتقول ناقص إيه.
- **`key_from_keyword`**: بتعمل مفتاح من كلمة. حروف الكلمة الأول (من غير تكرار) وبعدين باقي الأبجدية.
  مثال: SECURITY بتدي `SECURITYABDFGHJKLMNOPQVWXZ`.
- **`random_key`**: بتعمل ترتيب عشوائي باستخدام `secrets.SystemRandom`، وده مولّد عشوائي **آمن** من نظام التشغيل (مش `random` العادي اللي ممكن يتوقع).
""")

unit("cryptolab/classical/monoalphabetic.py", ["_substitute", "encrypt", "decrypt"], """
- **`_substitute`**: بتعمل dictionary (جدول تحويل) من source لـ target، للحروف الكابيتال والصغيرة. وبعدين كل حرف في النص بيتبدل من الجدول. `table.get(ch, ch)` معناها: لو الحرف مش في الجدول (مسافة مثلاً) سيبه زي ما هو.
- **`encrypt`**: الجدول من الأبجدية → المفتاح.
- **`decrypt`**: نفس الدالة بس **بالعكس**: من المفتاح → الأبجدية.

? عدد المفاتيح 26! (حوالي 4×10^26)، يبقى ليه مش آمن؟
لأن نفس الحرف دايمًا بيتحول لنفس الحرف، فنسب تكرار الحروف في الإنجليزي (E هو الأكتر، بعده T و A...) بتفضل ظاهرة في الـ ciphertext. المهاجم بيعمل **frequency analysis** ويعرف الحروف من غير ما يجرب مفاتيح. جرّب زرار Example 2 وبعده Frequency analysis.
""")

# ------------------------------------------------------------------ Playfair
part("الجزء 4: Playfair cipher", """
**الفكرة:** مصفوفة 5×5 من الكلمة المفتاحية، والتشفير بيتم على **زوج حروف** (digraph) مش حرف حرف. I و J في خانة واحدة عشان الأبجدية 26 حرف والمصفوفة 25 خانة بس.

القواعد لكل زوج:
- **نفس الصف**: كل حرف ياخد اللي على **يمينه** (ولو في آخر الصف يلف للأول).
- **نفس العمود**: كل حرف ياخد اللي **تحته**.
- **غير كده (مستطيل)**: كل حرف ياخد الحرف اللي في **نفس صفه** وفي **عمود الحرف التاني**.
- فك التشفير: يمين بتبقى شمال، وتحت بتبقى فوق.
""")

unit("cryptolab/classical/playfair.py", ["GRID_ALPHABET", "build_matrix", "_positions", "_filler_for"], """
- `GRID_ALPHABET`: الأبجدية من غير J (25 حرف).
- **`build_matrix`**: بتاخد حروف الكلمة المفتاحية (بعد ما تحوّل J لـ I) وبعدها باقي الحروف، وبتشيل التكرار. بعدين بتقطّع الـ 25 حرف لـ 5 صفوف كل صف 5 حروف (`seen[r*5:(r+1)*5]`).
- **`_positions`**: dictionary بيقول كل حرف في أنهي (صف، عمود). عشان نلاقي مكان أي حرف بسرعة.
- **`_filler_for`**: حرف الحشو. عادة X، ولو الحرف نفسه X نحط Q (عشان ميبقاش XX).
""")

unit("cryptolab/classical/playfair.py", "prepare_plaintext", """
دي اللي بتعمل **الـ normalization والـ padding**:
1. `letters_only(...).replace("J", "I")`: حروف بس، كابيتال، و J بتبقى I.
2. بنمشي على الحروف بـ `while`:
   - لو فاضل حرف واحد في الآخر (`b is None`): نكمّله بـ X. ده **padding** للطول الفردي.
   - لو الحرفين زي بعض (`a == b`): نحط X بينهم، ونزود `i` بواحد **بس**، عشان الحرف التاني يبدأ الزوج اللي بعده.
   - غير كده: الزوج عادي ونزود `i` باتنين.

مثال: BALLOON تبقى `BA LX LO ON`، اتحطت X بين الـ L و L.
""")

unit("cryptolab/classical/playfair.py", ["_transform_pair", "encrypt_with_steps", "decrypt"], """
- **`_transform_pair`**: قلب Playfair. `direction` بتبقى +1 للتشفير و-1 لفك التشفير:
  - نفس الصف (`ra == rb`): العمود `+ direction`، و`% 5` عشان يلف.
  - نفس العمود (`ca == cb`): الصف `+ direction`.
  - مستطيل: `matrix[ra][cb] + matrix[rb][ca]`، يعني كل حرف ياخد عمود التاني. القاعدة دي **هي هي** في التشفير وفك التشفير.
  - بترجع النتيجة واسم القاعدة اللي اتطبقت عشان نعرضها في البرنامج.
- **`encrypt_with_steps`**: بتجهّز النص، وتشفر كل زوج، وبتحتفظ بالخطوات عشان الواجهة تعرض `HI -> BM (rectangle)`.
- **`decrypt`**: لازم يكون عدد الحروف **زوجي** (لأن الـ ciphertext دايمًا أزواج)، وإلا ترمي خطأ. وبعدين تطبق `direction=-1`.
""")

unit("cryptolab/classical/playfair.py", "remove_fillers", """
بعد فك التشفير الـ X اللي اتحطت كحشو بتفضل موجودة (HIDETHEGOLD...TRE**X**ESTUMP). الدالة دي **بتخمّن** وتشيلها:
- لو X في مكان تاني حرف في زوج، وقبلها وبعدها نفس الحرف (L X L)، يبقى غالبًا حشو.
- لو X في الآخر بعد حرف، يبقى غالبًا padding.

> ليه "تخمين"؟ لأن لو الرسالة الأصلية فيها X حقيقية في نفس المكان مش هنقدر نفرّق. عشان كده البرنامج بيعرض الاتنين: النتيجة الخام والتخمين.

? نقاط ضعف Playfair؟
لسه substitution بس على أزواج، والأزواج الممكنة 600 بس، فتحليل تكرار الأزواج (TH, HE, IN) بيكسره. وكمان لو AB→XY يبقى BA→YX، والحرف عمره ما بيتشفر لنفسه.
""")

# ------------------------------------------------------------------ Transposition
part("الجزء 5: Columnar Transposition", """
**الفكرة:** الحروف **مبتتغيرش**، اللي بيتغير **ترتيبها** بس. بنكتب الرسالة صفوف تحت المفتاح، وبنقرا الأعمدة بترتيب حروف المفتاح أبجديًا.
```
المفتاح:  Z E B R A S
الترتيب:  6 3 2 4 1 5      (A=1, B=2, E=3, R=4, S=5, Z=6)
          W E A R E D
          I S C O V E
          R E D X X X      <- 3 حروف X حشو
نقرا عمود A الأول (EVX) ثم B (ACD) ثم E (ESE) ثم R (ROX) ثم S (DEX) ثم Z (WIR)
النتيجة: EVXACDESEROXDEXWIR
```
""")

unit("cryptolab/classical/transposition.py", ["column_order", "make_grid"], """
- **`column_order`**: أهم سطر هو
  `sorted(range(len(k)), key=lambda i: (k[i], i))`
  بيرتب **أرقام الأعمدة** (0، 1، 2...) حسب الحرف اللي فوقها. ولو حرفين زي بعض (زي TOMATO فيها حرفين O)، الـ `i` بيخلّي الأول من الشمال يتقري الأول.
  النتيجة لـ ZEBRAS: `[4, 2, 1, 3, 5, 0]` يعني نقرا عمود 4 (A) الأول، بعده 2 (B)، وهكذا.
  المفتاح ممكن يبقى حروف أو أرقام (زي 4312).
- **`make_grid`**: بتعمل normalization (حروف بس) وبتحسب الـ **padding**:
  `(-len(text)) % cols` دي حيلة رياضية بتقول ناقصنا كام حرف عشان نوصل لمضاعف عدد الأعمدة. مثلاً 15 حرف و6 أعمدة: `(-15) % 6 = 3`، فنضيف 3 X.
""")

unit("cryptolab/classical/transposition.py", ["encrypt", "decrypt"], """
- **`encrypt`**: لكل عمود بالترتيب (`for c in order`) بناخد الحرف رقم c من كل صف ونلزقهم.
- **`decrypt`**: العكس:
  1. لازم الطول يكون مضاعف عدد الأعمدة، وإلا خطأ.
  2. `nrows` = عدد الصفوف = الطول ÷ عدد الأعمدة.
  3. بنقطّع الـ ciphertext لقطع طول كل واحدة `nrows`. القطعة الأولى هي أول عمود اتقري (`order[0]`)، فبنحطها في مكانها `columns[col]`.
  4. بعدين نقرا صف صف: `columns[c][r]`.
- حروف X اللي في الآخر هي الـ padding، وبتفضل ظاهرة بعد فك التشفير.

? نقاط الضعف؟
نسب تكرار الحروف هي **نفس** نسب الإنجليزي بالظبط، فالمهاجم يعرف إنها transposition. بعدين يجرب عدد أعمدة مختلف ويرتب الأعمدة لحد ما تظهر أزواج مألوفة زي TH و HE (anagramming).
""")

# ------------------------------------------------------------------ DES
part("الجزء 6: DES", """
**DES**: block cipher، الـ block حجمه **64 bit**، والمفتاح 64 bit منهم **56 فعّالين** (كل byte فيه bit للـ parity)، و**16 round**.

عندنا **نسختين** من DES، وده قرار مقصود:
1. `modern/des_lib.py`: **بالمكتبة** (pycryptodome)، ودي اللي بتشفر الرسايل في صفحة DES. الـ PDF بيسمح بمكتبة.
2. `modern/des_course.py`: **مكتوبة يدوي** على block واحد، عشان **نعرض كل round** في صفحة "DES rounds". وبنتأكد إن نتيجتها هي هي نتيجة المكتبة.

**هيكل Feistel:**
```
L(i) = R(i-1)
R(i) = L(i-1) XOR f(R(i-1), K(i))
```
الجميل فيه إن فك التشفير هو **نفس الخطوات** بس المفاتيح بالعكس (K16 الأول)، ومش محتاجين نعكس الدالة f.
""")

unit("cryptolab/modern/des_course.py", [("FP = [0] * 64", 3), "SHIFTS"], """
الملف فيه جداول DES الرسمية (IP, E, P, PC1, PC2, SBOX) من معيار FIPS 46-3. **الأرقام فيها بتبدأ من 1** مش 0.
- **`FP`** (Final Permutation) هي **معكوس** IP. بدل ما نكتبها يدوي ونغلط، بنحسبها: لو IP بتاخد bit رقم `_in` وتحطه في مكان `_out`، يبقى FP بتعمل العكس.
- **`SHIFTS`**: كام bit بنلف مفتاح كل round (1 أو 2). مجموعهم 28، فبعد الـ 16 round المفتاح بيرجع لأوله.
""")

unit("cryptolab/modern/des_course.py", ["hex_to_bits", "permute", "xor", "rotate_left"], """
- **`hex_to_bits`**: بتحوّل hex (16 خانة) لـ list فيها 64 رقم كلهم 0 أو 1. استخدمنا list عشان نقدر **نطبع كل خطوة** ونشوف الـ bits.
  `(value >> (nbits - 1 - i)) & 1` بتطلّع bit رقم i من الشمال.
- **`permute`**: **أهم دالة مساعدة**: بتعيد ترتيب الـ bits حسب جدول. `bits[pos - 1]` بنطرح 1 لأن الجداول بتبدأ من 1. نفس الدالة بتنفذ IP و FP و E و P و PC1 و PC2.
  (E بتطلّع 48 من 32 لأن الجدول فيه أرقام متكررة، و PC2 بتطلّع 48 من 56 لأنها بتسيب بعض الـ bits.)
- **`xor`**: XOR بين listتين bit بـ bit.
- **`rotate_left`**: لف لليسار: `bits[n:] + bits[:n]`.
""")

unit("cryptolab/modern/des_course.py", "generate_subkeys", """
**Key schedule:** بتطلّع 16 مفتاح (K1 لـ K16) كل واحد 48 bit:
1. **PC-1**: من 64 bit لـ 56 (بتشيل bits الـ parity وبترتب).
2. نقسم لنصين **C** و **D**، كل واحد 28 bit.
3. كل round: نلف C و D لليسار 1 أو 2 (حسب SHIFTS).
4. **PC-2** على C+D: من 56 لـ 48 bit، وده مفتاح الـ round ده.
""")

unit("cryptolab/modern/des_course.py", "sbox_substitution", """
**الـ S-boxes**: الخطوة الوحيدة **اللي مش linear** في DES، ودي اللي بتعمل **confusion**. من غيرها DES كان هيتكسر بالجبر.
- الـ 48 bit بيتقسموا لـ 8 قطع، كل قطعة 6 bit، وكل قطعة بتروح لـ S-box مختلف.
- **الصف** = أول bit وآخر bit (رقم من 0 لـ 3).
- **العمود** = الـ 4 bits اللي في النص (رقم من 0 لـ 15).
- القيمة من الجدول (0 لـ 15) بتتحول لـ 4 bit.
- يعني 8 × 4 = **32 bit** خارجين.

مثال: القطعة `011000`: الصف = `0`و`0` = 0، العمود = `1100` = 12. من S1، الصف 0 والعمود 12 = 5 = `0101`.
""")

unit("cryptolab/modern/des_course.py", "feistel_f", """
**الدالة f**: الـ 4 خطوات اللي الـ PDF طالب شرحهم:
1. **Expansion E**: من 32 لـ 48 bit (بنكرر بعض الـ bits) عشان الحجم يبقى زي حجم مفتاح الـ round.
2. **XOR** مع مفتاح الـ round (48 bit): هنا المفتاح بيدخل.
3. **S-boxes**: من 48 لـ 32 bit (confusion).
4. **Permutation P**: بيوزّع الـ bits، فخرج كل S-box يأثر على كذا S-box في الـ round اللي بعده (**diffusion**).
- `trace` بتسجّل كل خطوة عشان صفحة DES rounds تعرضها.
""")

unit("cryptolab/modern/des_course.py", ["_run_rounds", "encrypt_block", "decrypt_block"], """
- **`_run_rounds`**:
  1. **IP** (Initial Permutation) على الـ 64 bit.
  2. نقسم لـ L و R، كل واحد 32.
  3. 16 مرة: `new_left = right` و `new_right = left XOR f(right, K)`. ده **Feistel** بالظبط.
  4. في الآخر **بنبدّل** النصين (`right + left`) وبعدين **FP**.
- **`encrypt_block`**: بتولّد المفاتيح وتشغّل الـ rounds.
- **`decrypt_block`**: **نفس الدالة بالظبط** بس `subkeys[::-1]`، يعني المفاتيح بالعكس. دي ميزة Feistel.

**إثبات إن الكود صح:** المثال المشهور (plaintext `0123456789ABCDEF` والمفتاح `133457799BBCDFF1`) بيطلع `85E813540F0AB405`، وده نفس الرقم الموجود في المراجع ونفس نتيجة مكتبة pycryptodome. وكمان الاختبارات بتقارن مع المكتبة على 100 block عشوائي.
""")

unit("cryptolab/modern/des_lib.py", ["encrypt", "decrypt"], """
تشفير الرسايل الحقيقي بالمكتبة:
- **Mode CBC**: كل block بيتعمل له XOR مع الـ ciphertext اللي قبله قبل التشفير، فلو فيه blocks زي بعض مش هتطلع زي بعض (عكس ECB).
- **IV** عشوائي 8 bytes لكل رسالة: فنفس الرسالة بتطلع ciphertext مختلف كل مرة. الـ IV **مش سري** وبيتبعت مع الرسالة.
- **PKCS#7 padding** (`pad`): DES بيشتغل على 8 bytes، فلو ناقص n bytes بنضيف n bytes قيمة كل واحد فيهم n. ولو الرسالة مظبوطة أصلاً بنضيف block كامل (8 bytes قيمتهم 8)، عشان فك التشفير يعرف دايمًا يشيل كام.
- **`decrypt`**: بعد فك التشفير `unpad` بتتأكد إن الـ padding سليم. لو المفتاح غلط، الناتج عشوائي والـ padding غالبًا مش هيبقى سليم، فبنرمي خطأ "padding is incorrect".

> ملاحظة: DES-CBC **مفيهوش** تحقق من سلامة البيانات، فأحيانًا (احتمال صغير) الناتج الغلط يعدّي من فحص الـ padding. صفحة DES بتوضح ده، وده بالظبط اللي AES-GCM بيحله.

? ليه DES مبقاش آمن؟
- المفتاح 56 bit = 2^56 احتمال تقريبًا (7×10^16)، وده قليل: جهاز EFF كسره في 56 ساعة سنة 1998، ودلوقتي أقل من يوم.
- الـ block صغير (64 bit)، فبعد حوالي 32 GB بيانات بمفتاح واحد بيحصل تكرار في الـ blocks بيسرّب معلومات (هجوم Sweet32).
- NIST سحبته رسميًا سنة 2005.
""")

# ------------------------------------------------------------------ AES
part("الجزء 7: AES-GCM", """
**AES:** الـ block حجمه **128 bit** (مصفوفة 4×4 bytes اسمها state). المفتاح **128 أو 192 أو 256** bit، وعدد الـ rounds **10 أو 12 أو 14** على الترتيب.

كل round فيه 4 خطوات:
- **SubBytes**: كل byte بيتبدل من S-box (non-linear): **confusion**.
- **ShiftRows**: صف رقم r بيلف لليسار r خانة.
- **MixColumns**: كل عمود بيتضرب في مصفوفة ثابتة، فكل byte في الخرج بيعتمد على الـ 4 bytes بتوع العمود: **diffusion**. (مش موجودة في آخر round.)
- **AddRoundKey**: XOR مع مفتاح الـ round.

**GCM** = تشفير (counter mode) + **tag** حجمه 16 byte للتحقق (authentication). لو أي حاجة اتغيرت، فك التشفير **بيرفض** ومش بيطلّع أي plaintext.

| | DES | AES |
|---|---|---|
| Block | 64 bit | 128 bit |
| المفتاح | 56 bit | 128/192/256 bit |
| Rounds | 16 | 10/12/14 |
| الهيكل | Feistel | SPN |
| Brute force | ممكن | مستحيل عمليًا |
""")

unit("cryptolab/modern/aes_gcm.py", ["KEY_SIZES", "ROUNDS", "NONCE_SIZE", "TAG_SIZE", "NonceGuard", "_guard"], """
- `KEY_SIZES`: عدد الـ bits مقابل عدد الـ bytes (128→16 وهكذا).
- `NONCE_SIZE = 12`: الـ nonce بتاع GCM حجمه الموصى بيه 12 byte.
- **`NonceGuard`**: حماية إضافية لقاعدة "**ممنوع تكرار الـ nonce مع نفس المفتاح**":
  - بتحتفظ بـ set فيه بصمة SHA-256 لـ (المفتاح + الـ nonce). **مبنخزّنش المفتاح نفسه**، بنخزن البصمة بس.
  - لو نفس الاتنين اتكرروا، بترمي خطأ وترفض التشفير.

? إيه اللي يحصل لو الـ nonce اتكرر مع نفس المفتاح؟
الـ keystream بيبقى هو هو، فـ C1 XOR C2 = P1 XOR P2، يعني بيتكشف XOR الرسالتين. وكمان المهاجم يقدر يحسب مفتاح الـ authentication ويزوّر tags.
""")

unit("cryptolab/modern/aes_gcm.py", ["generate_key", "encrypt", "decrypt"], """
- **`generate_key`**: `get_random_bytes` من المكتبة بتستخدم المولّد العشوائي الآمن بتاع نظام التشغيل.
- **`encrypt`**:
  1. لو مفيش nonce متبعت (الحالة العادية)، بيتولّد واحد عشوائي **جديد** لكل رسالة.
  2. `_guard.register`: نتأكد إنه مش متكرر.
  3. `AES.new(key, AES.MODE_GCM, nonce=...)`.
  4. `cipher.update(aad)`: الـ **AAD** (Associated Data) بيانات **مش متشفرة بس محمية** بالـ tag، زي header فيه رقم الرسالة. لو حد غيّرها، التحقق يفشل.
  5. `encrypt_and_digest` بترجع الـ ciphertext والـ tag.
- **`decrypt`**: `decrypt_and_verify` **بتتحقق من الـ tag الأول**. لو المفتاح غلط أو الـ ciphertext أو الـ tag أو الـ AAD اتغيّر، بترمي `ValueError("MAC check failed")`. إحنا بنمسكه ونرمي رسالة أوضح.

> في البرنامج 3 اختبارات فشل: مفتاح غلط، قلب bit في الـ ciphertext، وتعديل الـ AAD. الـ 3 لازم يفشلوا، وده المطلوب.

? إزاي نحمي المفتاح؟
يتولّد عشوائي بمولّد آمن، ومينكتبش في الكود، ومينتخزنش جنب البيانات. يتحط في key vault أو HSM أو TPM، أو يتشفر بمفتاح تاني (envelope encryption زي الـ hybrid). ويتغيّر كل فترة (rotation).
""")

# ------------------------------------------------------------------ RSA
part("الجزء 8: RSA", """
**المفاهيم:**
- **Public key** (e, n): أي حد ممكن ياخده ويشفر بيه.
- **Private key** (d, n): صاحبه بس اللي معاه، وهو اللي بيفك.
- **الأعداد الأولية**: ضرب p × q سهل، بس لو n كبيرة (2048 bit) تحليلها لـ p و q **مستحيل عمليًا**. على ده أمان RSA كله.
- **Modular arithmetic**: كل الحسابات mod n (باقي القسمة).
- **Euler's totient**: φ(n) = (p-1)(q-1). ونظرية أويلر بتضمن إن (m^e)^d = m mod n لما e·d ≡ 1 mod φ.

**المثال اللي لازم تحفظوه:**
```
p = 61, q = 53
n = 61 × 53 = 3233
phi = 60 × 52 = 3120
e = 17                   (gcd(17, 3120) = 1)
d = 2753                 (17 × 2753 = 46801 = 15×3120 + 1)
تشفير m = 65:   c = 65^17 mod 3233 = 2790
فك:             m = 2790^2753 mod 3233 = 65
```
**حساب d بالـ Extended Euclid:**
```
3120 = 183×17 + 9
  17 =   1×9  + 8
   9 =   1×8  + 1
1 = 9 - 8 = 9 - (17 - 9) = 2×9 - 17 = 2×(3120 - 183×17) - 17 = 2×3120 - 367×17
d = -367 mod 3120 = 2753
```
""")

unit("cryptolab/modern/rsa_tools.py", ["is_prime", "extended_gcd", "mod_inverse"], """
- **`is_prime`**: بنقسم على كل الأرقام الفردية لحد الجذر التربيعي. لو مفيش ولا واحد قسم، يبقى أولي. (كفاية لحد الجذر لأن لو فيه عامل أكبر منه يبقى لازم فيه عامل أصغر منه.)
- **`extended_gcd`**: خوارزمية إقليدس الممتدة (recursive). بترجع g و x و y بحيث `a·x + b·y = g`.
- **`mod_inverse`**: لو `gcd(e, phi) = 1` يبقى x هو معكوس e، يعني ده **d**. الـ `% phi` عشان نخليه موجب (زي -367 → 2753). لو الـ gcd مش 1 يبقى مفيش معكوس، ونرمي خطأ: عشان كده لازم e تكون coprime مع phi.
""")

unit("cryptolab/modern/rsa_tools.py", ["square_and_multiply", "toy_rsa"], """
- **`square_and_multiply`**: طريقة حساب أُس كبير mod n من غير ما الرقم يكبر. بنمشي على bits الأُس من الشمال: مع كل bit **نربّع**، ولو الـ bit = 1 **نضرب** كمان في الأساس. وبعد كل عملية ناخد mod. الدالة بتسجل الخطوات عشان البرنامج يعرضها.
  مثال 65^17: الـ 17 = `10001`، فبنربّع 4 مرات ونضرب مرتين.
- **`toy_rsa`**: بتعمل RSA كامل على أرقام صغيرة:
  - بتتأكد إن p و q أوليين ومختلفين، وإن `1 < e < phi` و`gcd(e, phi) = 1`، وإن `m < n` (لازم الرسالة تكون أصغر من n).
  - بتحسب n و phi و d و c وبعدين m تاني، و`check = e·d mod phi` لازم يطلع 1.

> ده **textbook RSA** للتعليم بس. من غير padding بيبقى deterministic (نفس m → نفس c) وفيه هجمات. الحقيقي بيستخدم OAEP.
""")

unit("cryptolab/modern/rsa_tools.py", ["generate_keypair", "max_message_len", "oaep_encrypt", "oaep_decrypt"], """
- **`generate_keypair`**: المكتبة بتولّد p و q عشوائيين كبار، n = 2048 bit، و e = 65537. وبنرفض أي مفتاح أقل من 2048.
- **OAEP**: padding بيخلط الرسالة مع **بيانات عشوائية** و hash (SHA-256)، فنفس الرسالة بتطلع ciphertext مختلف كل مرة، وأي تعديل بيتكشف.
- **`max_message_len`**: أقصى حجم = `k - 2×hLen - 2` = 256 - 64 - 2 = **190 byte** لمفتاح 2048 مع SHA-256.
- **`oaep_encrypt`**: لو الرسالة أكبر من 190، بنرفض برسالة بتقول استخدم hybrid encryption.
- **`oaep_decrypt`**: لازم private key، ولو المفتاح غلط OAEP بيرفض ("Incorrect decryption").

? ليه RSA مش مناسب للرسايل الكبيرة؟
1. حد الحجم 190 byte.
2. RSA أبطأ من AES بحوالي 1000 مرة.
3. الحل: **hybrid**، RSA يشفر مفتاح AES بس (32 byte).

? ليه e = 65537؟
عدد أولي، وفي الـ binary `10000000000000001` (فيه 1 مرتين بس) فالتشفير سريع، وكبير كفاية يمنع هجمات الـ e الصغيرة.
""")

# ------------------------------------------------------------------ Hybrid
part("الجزء 9: Hybrid encryption", """
**ليه؟** AES سريع وبيشفر أي حجم، بس الطرفين لازم يكون معاهم نفس المفتاح السري (مشكلة توزيع المفاتيح). RSA بيحل المشكلة دي، بس بطيء وحجمه محدود. **الحل: نستخدم الاتنين.** وده بالظبط اللي HTTPS (TLS) و PGP بيعملوه.
```
Alice (معاها public key بتاع Bob):
  1. مفتاح AES عشوائي 256 bit
  2. تشفر الرسالة بـ AES-GCM           -> nonce, ciphertext, tag
  3. تشفر مفتاح AES بـ RSA-OAEP         -> encrypted_key (256 byte)
  4. تبعت الأربعة
Bob (معاه private key):
  5. يفك encrypted_key بالـ private key -> مفتاح AES
  6. يفك الرسالة بـ AES-GCM ويتأكد من الـ tag
```
""")

unit("cryptolab/modern/hybrid.py", ["HybridPackage", "encrypt", "decrypt"], """
- **`HybridPackage`**: `@dataclass` بتعمل class بسيط يشيل الأربع حاجات اللي بتتبعت.
- **`encrypt`**: بتنفذ خطوات Alice الأربعة. بترجع كمان `session_key` **عشان العرض بس** (البرنامج يوريك إن Bob رجّع نفس المفتاح). في الحقيقة المفتاح ده ميتبعتش أبدًا من غير تشفير.
- **`decrypt`**: خطوات Bob: RSA الأول يرجّع مفتاح AES، وبعدين AES-GCM يفك الرسالة.
- لو Eve جربت بالـ private key بتاعها: `oaep_decrypt` بترمي خطأ في الخطوة 5، والرسالة متتفكش.
- لو حد عدّل الـ ciphertext: الخطوة 5 تنجح بس الـ tag في الخطوة 6 بيكشف التعديل.

> الكود نفسه قصير جدًا لأنه بيعيد استخدام `aes_gcm` و `rsa_tools`. ده من فوايد تقسيم المشروع.
""")

# ------------------------------------------------------------------ Hash / HMAC
part("الجزء 10: SHA-256 و HMAC", """
**SHA-256**: hash function بتاخد أي حجم بيانات وتطلّع **256 bit** (64 خانة hex). خصايصها:
- **Deterministic**: نفس الـ input بيطلع نفس الـ hash دايمًا.
- **One-way**: مينفعش ترجع منه للرسالة.
- **Collision resistant**: صعب جدًا تلاقي رسالتين ليهم نفس الـ hash.
- **Avalanche**: تغيير حرف واحد بيغيّر حوالي **نص** الـ bits (حوالي 128 من 256).

**HMAC**: hash **بمفتاح سري**. بيدي:
- **Integrity**: الرسالة متغيرتش.
- **Authentication**: الرسالة جاية من حد معاه المفتاح.
""")

unit("cryptolab/modern/hashing.py", ["sha256_hex", "bit_difference", "change_one_character"], """
- **`sha256_hex`**: `hashlib.sha256(data).hexdigest()` من مكتبة Python الأساسية.
- **`bit_difference`**: بنحوّل الـ hashين لأرقام ونعمل XOR. أي bit مختلف هيطلع 1، و`count("1")` بتعدهم. ده بيثبت الـ avalanche (تقريبًا 128).
- **`change_one_character`**: بتعمل تغيير صغير جدًا (تقلب حجم آخر حرف، fun → fuN) عشان اختبار الـ avalanche.

? ليه الـ hashing مش encryption؟
الـ encryption بيترجع بالمفتاح، والـ hash مفيهوش مفتاح ومينفعش يترجع. وكمان حجمه ثابت مهما كانت الرسالة كبيرة، فأكيد فيه معلومات ضاعت. وأي حد يقدر يحسب الـ hash، فهو مش بيخبي البيانات.

? ينفع نخزن الباسوردات بـ SHA-256؟
لأ، لأنه **سريع جدًا** والمهاجم يجرب مليارات الباسوردات في الثانية. الصح: Argon2 أو bcrypt أو scrypt مع **salt**، ودول بطيئين عن قصد.
""")

unit("cryptolab/modern/hashing.py", ["generate_hmac_key", "hmac_sha256", "hmac_verify"], """
- **`generate_hmac_key`**: 32 byte عشوائي من `secrets` (مولّد آمن).
- **`hmac_sha256`**: `hmac.new(key, message, hashlib.sha256)`. التركيبة من جوه:
  `HMAC(K, m) = H((K ⊕ opad) || H((K ⊕ ipad) || m))`. مينفعش المفتاح يبقى فاضي.
- **`hmac_verify`**: المستقبل **بيحسب الـ HMAC تاني** بالمفتاح بتاعه ويقارنه بالـ tag اللي وصل.
  المقارنة بـ `hmac.compare_digest` وده **constant time**، يعني بياخد نفس الوقت مهما كان مكان الاختلاف، عشان المهاجم ميعرفش من الوقت كام حرف صح (timing attack).

> اختبارات الفشل في البرنامج: تغيير 250 لـ 950 في الرسالة يخلي التحقق يفشل، ومفتاح تاني يخلي التحقق يفشل.

? الفرق بين hash و HMAC و digital signature؟
الـ hash من غير مفتاح وأي حد يحسبه. الـ HMAC بمفتاح مشترك، بس الطرفين معاهم نفس المفتاح فمفيش **non-repudiation** (أي واحد فيهم كان ممكن يعمله). الـ signature بالـ private key، فصاحبها بس اللي يقدر يعملها.
""")

# ------------------------------------------------------------------ OTP
part("الجزء 11: One-Time Passwords", """
- **HOTP** (RFC 4226): الكود = `Truncate(HMAC-SHA1(secret, counter)) mod 10^6`. الـ counter بيزيد واحد مع كل كود.
- **TOTP** (RFC 6238): نفس HOTP بس `counter = floor(الوقت / 30 ثانية)`. ده اللي بيستخدمه Google Authenticator.
- **Shared secret**: سر عشوائي (Base32) السيرفر بيعمله مرة واحدة وقت التسجيل وبيديه للمستخدم كـ **QR code**. أي حد معاه السر يقدر يطلّع أكواد، عشان كده لازم يتخزن متشفر.
- **Time synchronization**: ساعة الموبايل وساعة السيرفر لازم يكونوا قريبين. السيرفر بيقبل الخطوة اللي قبل واللي بعد (±30 ثانية) عشان فرق الساعات وبطء الكتابة.
""")

unit("cryptolab/modern/otp.py", ["INTERVAL", "DIGITS", "new_secret", "_clean_secret", "_clean_code"], """
- `INTERVAL = 30` ثانية و`DIGITS = 6` أرقام.
- **`new_secret`**: `pyotp.random_base32(32)` بتعمل سر عشوائي، 32 خانة Base32 = 160 bit.
- **`_clean_secret`**: بتشيل المسافات وتكبّر الحروف، وبتجرب تعمل كود عشان تتأكد إن السر Base32 سليم (الحروف المسموحة A-Z و 2-7). لو لأ، بترمي رسالة واضحة.
- **`_clean_code`**: لو الكود مش 6 أرقام بالظبط بترجع `None`، فالتحقق يرجع False من غير ما البرنامج يقع.
""")

unit("cryptolab/modern/otp.py", ["totp_code", "totp_verify", "seconds_remaining", "time_step"], """
- **`totp_code`**: الكود في وقت معين (`for_time`). لو مفيش وقت، بياخد دلوقتي. بنستخدم `for_time` في اختبار الكود المنتهي: بنعمل كود لوقت **من 90 ثانية فاتت**.
- **`totp_verify`**: `valid_window=1` معناها يقبل الخطوة الحالية والقبلها واللي بعدها. فالكود اللي عمره 30 ثانية يتقبل، أما اللي عمره 90 ثانية (3 خطوات) **يترفض: expired**.
- **`seconds_remaining`**: فاضل كام ثانية على الكود الجاي (العداد اللي في الشاشة).
- **`time_step`**: رقم الخطوة = الوقت بالثواني ÷ 30. ده الـ counter بتاع TOTP.
""")

unit("cryptolab/modern/otp.py", ["hotp_code", "hotp_verify"], """
- **`hotp_code`**: الكود لـ counter معين.
- **`hotp_verify`** (السيرفر):
  - بيجرب الـ counter الحالي واللي بعده لحد `look_ahead` (3). ده **الـ look-ahead window**: لو المستخدم داس على الزرار كذا مرة من غير ما يدخل، السيرفر يلحقه.
  - لو لقى تطابق، بيرجع رقم الـ counter اللي اتطابق، والسيرفر يخزن `match + 1`. **فنفس الكود مينفعش يستخدم تاني** (replay protection).
  - لو الكود بعيد أكتر من 3، بيترفض (out of window).
""")

# ------------------------------------------------------------------ GUI
part("الجزء 12: الواجهة (GUI)", """
الواجهة متقسمة كده:
- `gui/theme.py`: الألوان والخطوط وشكل الزراير.
- `gui/base.py`: الكلاس **`Page`** اللي كل الصفحات بتورث منه، و**`OutputPanel`** (مربع النتايج).
- `gui/pages_*.py`: صفحة لكل خوارزمية.
- `gui/app.py`: النافذة الرئيسية والقائمة الجانبية.
""")

unit("cryptolab/gui/app.py", ["NAVIGATION", "CryptoLabApp.__init__", "CryptoLabApp.show"], """
- **`NAVIGATION`**: لستة بالأقسام وجواها (المفتاح، الاسم اللي يظهر، كلاس الصفحة). القائمة الجانبية كلها بتتبني منها، فلو عايز تضيف صفحة جديدة تضيفها هنا بس.
- **`__init__`**: بيعمل النافذة، ويطبق الثيم، وبيحط `report_callback_exception` كـ **شبكة أمان تانية**: لو أي خطأ فلت من الصفحات يظهر في رسالة بدل ما البرنامج يقع.
- **`show`**: بتعرض صفحة:
  - الصفحة **بتتعمل أول مرة بس** تفتحها (lazy)، وبعد كده بتتحفظ في `_pages`. فالبرنامج بيفتح بسرعة، ولو رحت صفحة ورجعت النتايج بتفضل زي ما هي.
  - `pack_forget` بتخفي الصفحة القديمة، و`pack` بتعرض الجديدة، وبتلوّن الزرار في القائمة.
""")

unit("cryptolab/gui/base.py", ["Page._safe", "Page.add_button", "OutputPanel.check"], """
**دي أهم حاجة في متطلب "Handle invalid inputs without crashing":**
- **`_safe`**: أي زرار في البرنامج (عن طريق `add_button` و `add_entry`) بيتلف جوه الدالة دي. بتعمل:
  - `try`: تشغّل الأكشن.
  - `except Exception`: لو حصل أي خطأ (مفتاح غلط، hex غلط، رقم مش أولي...) بتكتب "Error" وسطر **FAIL أحمر** بالرسالة. **البرنامج مبيقعش.**
  - `finally`: بترجع شكل الماوس عادي.
- **`add_button`**: بتعمل زرار بستايل (أزرق primary، أبيض secondary، أحمر danger لاختبارات الفشل)، وبتلف الـ command بـ `_safe`.
- **`OutputPanel.check`**: لو الشرط صح تكتب PASS أخضر، لو غلط FAIL أحمر.

> الفكرة دي اسمها **Template Method**: الكلاس `Page` بيبني الشكل العام (العنوان، التبويبين، الفورم، الزراير، النتايج)، وكل صفحة بتكتب بس `build()` بالحقول والزراير بتوعها.
""")

unit("cryptolab/gui/pages_classical.py", ["CaesarPage"], """
مثال كامل لصفحة. كل الصفحات ماشية بنفس الشكل:
- `KEY`، `TITLE`، `SUBTITLE`، `THEORY_KEY` (النص اللي في تبويب Theory من `content.py`).
- `EXAMPLES`: المثالين المطلوبين في الـ PDF.
- **`build`**: بتضيف حقل الرسالة وحقل المفتاح والزراير. `line=1` معناها صف زراير تاني.
- **`round_trip`**: بتاخد الرسالة (`require` بترمي خطأ لو فاضية)، وتشفر، وتفك، وتعرض كل حاجة، وفي الآخر `o.check(rec == pt, ...)` تتأكد إن الناتج هو الأصل.
- **`brute_force`**: بتعرض الـ 26 احتمال وتلوّن الصح أخضر.

لاحظ إن **مفيش أي حسابات تشفير هنا**: الصفحة بتنادي `caesar.encrypt` و `caesar.decrypt` بس.
""")

unit("cryptolab/gui/pages_symmetric.py", ["AesPage.tamper"], """
مثال على **اختبار فشل مقصود**:
1. نشفر عادي.
2. `flip_bit(ct, 0, 0)`: نقلب أول bit في الـ ciphertext (كأن مهاجم عدّل).
3. نحاول نفك. `aes_gcm.decrypt` لازم ترمي `ValueError`.
4. بنعرض سطر **FAIL** أحمر (فك التشفير فشل)، وتحته **PASS** أخضر "Expected failure" (يعني ده المطلوب، والنظام اكتشف التعديل).
""")

unit("cryptolab/gui/pages_auth.py", ["OtpPage._tick"], """
الكود الكبير اللي بيتغير في صفحة OTP:
- كل ثانية `self.after(1000, self._tick)` بتنادي الدالة تاني (ده timer في Tkinter).
- بتعرض الكود الحالي (`123 456`) والثواني الباقية ورقم الخطوة.
- لو السر غلط، بتعرض الرسالة بدل الكود ومبتقعش.
""")

# ------------------------------------------------------------------ tests
part("الجزء 13: الاختبارات (Testing)", """
عندنا مستويين اختبار:
1. **Self-test** (`cryptolab/selftest.py`): فيه 19 اختبار بقيم رسمية منشورة (FIPS و RFC)، وبيشتغل من زرار في شاشة Home أو بـ `run.bat --selftest`.
2. **pytest** (فولدر `tests/`): فيه 101 اختبار، بيتشغل بـ `.venv\\Scripts\\python.exe -m pytest -q`.

القيم الرسمية اللي بنختبر بيها:
- DES: `0123456789ABCDEF` بالمفتاح `133457799BBCDFF1` تطلع `85E813540F0AB405`.
- SHA-256 لكلمة "abc" بيبدأ بـ `ba7816bf...` (من معيار FIPS 180).
- HMAC: المفتاح "Jefe" (RFC 4231).
- HOTP: الـ counter 0 يطلع `755224` (RFC 4226).
""")

unit("cryptolab/selftest.py", ["run"], """
- `_checks()` بترجع (اسم الاختبار، دالة) لكل اختبار.
- `run()` بتشغّل كل دالة جوه `try`، فلو اختبار وقع ميوقفش الباقي، ويتسجل FAIL مع السبب.
""")

unit("tests/test_symmetric.py", ["test_aes_gcm_wrong_key_fails", "test_aes_gcm_nonce_reuse_refused"], """
شكل اختبار pytest:
- أي دالة اسمها بيبدأ بـ `test_` pytest بيشغلها لوحده.
- `with pytest.raises(ValueError, match="...")`: الاختبار **ينجح لو حصل الخطأ**. يعني بنختبر إن فك التشفير بمفتاح غلط **لازم يفشل**.
- اختبار الـ nonce: نشفر مرتين بنفس المفتاح ونفس الـ nonce، والمرة التانية لازم تترفض.
""")

unit("tests/test_gui.py", ["test_every_button_runs_without_crashing"], """
اختبار الواجهة: بيفتح **كل صفحة** و**بيدوس على كل زرار** (`btn.invoke()`)، ويتأكد إن مفيش خطأ فلت. وفيه اختبار تاني بيدخّل قيم غلط ويتأكد إنها بتظهر كـ FAIL. ده **الدليل** على متطلب "no crash".
""")

# ------------------------------------------------------------------ Q&A
part("الجزء 14: أسئلة متوقعة من الدكتور", """
? اشرح المشروع في دقيقة.
تطبيق desktop بـ Python و Tkinter، فيه قائمة بكل الخوارزميات المطلوبة. الكلاسيكي مكتوب يدوي، والحديث بمكتبات معروفة (pycryptodome و pyotp و hashlib). كل صفحة بتعرض الخطوات والنتيجة وحالات الفشل. كود التشفير منفصل عن الواجهة، وعليه 101 اختبار.

? ليه Python و Tkinter؟
Tkinter جاية مع Python فمش محتاجين تثبيت كبير، و Python فيها مكتبات تشفير موثوقة. والـ PDF قال GUI مفضّل.

? إيه الفرق بين symmetric و asymmetric؟
الـ symmetric مفتاح واحد مشترك للتشفير وفك التشفير، وسريع (AES). الـ asymmetric فيه زوج مفاتيح: public للتشفير و private للفك، وبطيء بس بيحل مشكلة توزيع المفاتيح (RSA).

? إيه الفرق بين confusion و diffusion؟
الـ confusion إن العلاقة بين المفتاح والـ ciphertext تبقى معقدة (S-boxes). الـ diffusion إن تغيير bit واحد يأثر على bits كتير في الناتج (P في DES، و ShiftRows و MixColumns في AES).

? ليه CBC محتاج IV؟ وهل هو سري؟
عشان نفس الرسالة متطلعش بنفس الـ ciphertext. ومش سري، بيتبعت مع الرسالة، بس لازم يكون عشوائي.

? إيه مشكلة ECB؟
الـ blocks المتشابهة بتطلع ciphertext متشابه، فشكل البيانات بيبان (زي صورة البطريق المشهورة).

? إيه الفرق بين AES-CBC و AES-GCM؟
الـ GCM بيضيف authentication tag، فأي تعديل بيتكشف. CBC لوحده بيخبي البيانات بس، ومبيعرفش لو حد عدّل فيها.

? يعني إيه AAD؟
بيانات مش متشفرة بس محمية بالـ tag، زي header أو رقم الرسالة. لو اتغيرت، التحقق يفشل.

? ليه nonce حجمه 12 byte؟
ده الحجم القياسي الموصى بيه لـ GCM، والمكتبة بتولّده عشوائي.

? ليه الـ classical ciphers مش آمنة؟
مساحة مفاتيح صغيرة (Caesar)، أو بتحافظ على نسب تكرار الحروف (Mono و Playfair و Transposition).

? إيه الـ padding في كل خوارزمية عندكم؟
Caesar و Mono مفيش. Playfair بـ X بين الحرفين المتشابهين وفي آخر الطول الفردي. Transposition بـ X لحد ما الصف يكمل. DES بـ PKCS#7. AES-GCM مش محتاج padding لأنه بيشتغل زي stream. RSA بيستخدم OAEP.

? إزاي فك التشفير في DES بيشتغل بنفس الدالة؟
بسبب هيكل Feistel: بنستخدم المفاتيح بالعكس، والـ XOR بيلغي نفسه، فالدالة f مش محتاجة تتعكس.

? إيه دور الـ S-box؟
هي الخطوة الوحيدة اللي مش linear، ومن غيرها DES كان هيبقى معادلات خطية سهل تتحل.

? إيه هو φ(n)؟
عدد الأرقام الأصغر من n واللي ملهاش عامل مشترك معاها. لـ n = p·q بيساوي (p-1)(q-1).

? ليه e و phi لازم يكونوا coprime؟
عشان يبقى لـ e معكوس mod phi (اللي هو d). لو مش coprime، مفيش d.

? لو حد عرف p و q يحصل إيه؟
يقدر يحسب phi وبعدها d، يعني الـ private key اتكشف.

? ليه بتستخدموا hybrid encryption؟
RSA بيحل مشكلة توزيع المفتاح، و AES بيشفر البيانات الكبيرة بسرعة. ده اللي HTTPS بيعمله.

? إيه اللي بيحصل لو Eve اعترضت الرسالة في الـ hybrid؟
معاها encrypted_key، بس من غير private key بتاع Bob متقدرش تفكه، يعني متقدرش تفك الرسالة.

? إزاي OTP بيحمي حتى لو الباسورد اتسرق؟
المهاجم محتاج كمان الكود اللي بيطلع من الموبايل اللي معاه السر (two-factor).

? ليه TOTP بيقبل ±30 ثانية؟
عشان فرق الساعات بين الموبايل والسيرفر، والوقت اللي المستخدم بياخده وهو بيكتب.

? إزاي HOTP بيمنع إن الكود يستخدم مرتين؟
السيرفر بيحرك الـ counter بعد أول استخدام ناجح، فنفس الكود بيبقى قديم.

? البرنامج بيتعامل إزاي مع input غلط؟
كل زرار ملفوف في `_safe()` اللي بتمسك أي exception وتعرضه FAIL أحمر. وفيه `report_callback_exception` كشبكة أمان تانية. واختبار الواجهة بيدوس على كل الزراير.

? فين المفاتيح متخزنة؟
في الذاكرة بس وقت ما البرنامج شغال، ومفيش ولا مفتاح متكتب في الكود. كلها بتتولد عشوائي (`get_random_bytes` و `secrets`). القيم الثابتة الوحيدة هي قيم الاختبار الرسمية.

? إيه حدود (limitations) المشروع؟
تعليمي بس، و Classical و DES مكسورين. مفيش تخزين آمن للمفاتيح، ولا شهادات تثبت الـ public key تبع مين. وسر OTP ظاهر في الشاشة للشرح.

? اذكر تهديدين أمنيين وحلهم.
1. التجسس أو MITM على واي فاي عام: الحل TLS (hybrid مع AES-GCM مع شهادات).
2. سرقة قاعدة بيانات الباسوردات: الحل Argon2 أو bcrypt مع salt، ومعاه TOTP.
(وكمان: تعديل طلبات API والحل HMAC، وسرقة لابتوب والحل تشفير الهارد بـ AES.)

? إزاي اتأكدتوا إن الكود صح؟
بقيم رسمية من المعايير (FIPS و RFC)، ومقارنة DES اليدوي بالمكتبة على 100 block عشوائي، و101 اختبار pytest.

? استخدمتوا AI؟
أيوه، Claude. ومكتوب بالتفصيل في الـ AI declaration، والمحادثة كاملة في `docs/AI_chat_history.md`.
""")

# ------------------------------------------------------------------ modifications
part("الجزء 15: تعديلات ممكن الدكتور يطلبها قدامك", """
بعد أي تعديل شغّل:
```
.venv\\Scripts\\python.exe -m pytest -q
run.bat
```

**1) خلّي TOTP صالح 60 ثانية بدل 30**
في `cryptolab/modern/otp.py` غيّر `INTERVAL = 30` لـ `INTERVAL = 60`. الصفحة هتعد من 60.
(اختبارات RFC الرسمية مبنية على 30، فـ `test_totp_rfc6238_vectors` هتفشل. ده طبيعي ووضّحه.)

**2) كبّر الـ look-ahead window بتاع HOTP لـ 5**
في `cryptolab/gui/pages_auth.py`، في دالة `hotp_verify`، غيّر `look_ahead=3` لـ `look_ahead=5`، وغيّر النص `checks {server} .. {server + 3}` لـ `+ 5`.

**3) ضيف مفتاح RSA حجمه 4096**
في `cryptolab/gui/pages_asymmetric.py`، في `RsaOaepPage.build`:
`["2048", "3072"]` تبقى `["2048", "3072", "4096"]`. (توليده بياخد ثواني.)

**4) خلّي حجم مفتاح AES الافتراضي 128**
في `pages_symmetric.py`، في `AesPage.build`: غيّر `"256"` في الـ combo لـ `"128"`، و`generate_key(256)` لـ `generate_key(128)`.

**5) غيّر حرف الحشو في Playfair من X لـ Z**
في `playfair.py`، في `_filler_for`: `return "Q" if letter == "X" else "X"` تبقى `return "Q" if letter == "Z" else "Z"`. (الاختبارات اللي متوقعة X هتفشل، وده متوقع.)

**6) خلّي Caesar يزق الأرقام كمان**
في `caesar.py`، في `_shift_char`، قبل `return ch` ضيف:
```
if "0" <= ch <= "9":
    return chr((ord(ch) - ord("0") + shift) % 10 + ord("0"))
```

**7) استخدم SHA-512 في HMAC بدل SHA-256**
في `hashing.py`، في `hmac_sha256`: `hashlib.sha256` تبقى `hashlib.sha512`. (اختبار RFC 4231 هيفشل لأنه لـ SHA-256.)

**8) ضيف مثال تالت لـ Caesar**
في `pages_classical.py` ضيف `("Hello World", "7")` لـ `EXAMPLES`، وزرار:
`self.add_button("Example 3", lambda: self.example(2), "secondary", line=1)`

> نصيحة: جرّبوا التعديلات دي بنفسكم **قبل** العرض، وبعدين ارجعوا للأصل بـ Ctrl+Z.
""")


# ============================================================ HTML
CSS = """
@page { size: A4; margin: 16mm 14mm 18mm 14mm;
  @bottom-center { content: "CryptoLab - شرح المشروع  |  " counter(page); font-family: 'Segoe UI', Tahoma, sans-serif; font-size: 9pt; color: #6b7280; } }
* { box-sizing: border-box; }
body { font-family: 'Segoe UI', Tahoma, Arial, sans-serif; font-size: 11.5pt; line-height: 1.75; color: #1f2937; margin: 0; }
h1 { font-size: 20pt; color: #1e3a5f; border-bottom: 3px solid #2563eb; padding-bottom: 4px; margin: 0 0 10px; break-before: page; break-after: avoid; }
h1.first { break-before: auto; }
p { margin: 6px 0; }
ul, ol { margin: 4px 0; padding-inline-start: 22px; }
li { margin: 2px 0; }
code { font-family: Consolas, monospace; font-size: 10pt; background: #eef2f8; padding: 0 4px; border-radius: 3px; unicode-bidi: isolate; direction: ltr; }
strong { color: #0f2a4a; }
pre.plain { direction: ltr; text-align: left; font-family: Consolas, monospace; font-size: 9.8pt; line-height: 1.45; background: #f3f5f9; border: 1px solid #dde2ea; border-radius: 6px; padding: 8px 12px; margin: 8px 0; white-space: pre-wrap; break-inside: avoid; }
table { border-collapse: collapse; margin: 8px 0; font-size: 10.5pt; }
th, td { border: 1px solid #c9d3e0; padding: 3px 10px; text-align: center; }
th { background: #dce6f2; }
.unit { margin: 14px 0 18px; }
.codehead { direction: ltr; text-align: left; font-family: Consolas, monospace; font-size: 9.5pt; color: #fff; background: #1e3a5f; padding: 4px 10px; border-radius: 6px 6px 0 0; break-after: avoid; }
.hl { direction: ltr; text-align: left; background: #fafbfd; border: 1px solid #dde2ea; border-top: none; border-radius: 0 0 6px 6px; margin: 0; padding: 6px 4px; }
.hl pre { margin: 0; font-family: Consolas, monospace; font-size: 9.2pt; line-height: 1.38; white-space: pre-wrap; word-break: break-word; }
.hl .linenos { color: #9aa5b5; padding-right: 10px; user-select: none; }
.explain { margin-top: 8px; border-right: 4px solid #2563eb; background: #f5f8ff; padding: 8px 14px; border-radius: 4px; }
.explain .label { font-weight: 700; color: #2563eb; margin-bottom: 2px; }
.tip { background: #fff8e6; border-right: 4px solid #f59e0b; padding: 6px 12px; margin: 8px 0; border-radius: 4px; break-inside: avoid; }
.qa { border: 1px solid #dde2ea; border-radius: 6px; margin: 8px 0; break-inside: avoid; }
.q { background: #eef2f8; font-weight: 700; padding: 5px 12px; color: #1e3a5f; }
.a { padding: 6px 12px; }
.cover { height: 250mm; display: flex; flex-direction: column; justify-content: center; text-align: center; }
.cover .t1 { font-size: 34pt; font-weight: 700; color: #1e3a5f; }
.cover .t2 { font-size: 18pt; color: #2563eb; margin-top: 4px; }
.cover .t3 { font-size: 12pt; color: #6b7280; margin-top: 18px; }
.cover table { margin: 28px auto 0; font-size: 12pt; }
.toc { columns: 1; font-size: 12pt; }
.toc li { margin: 4px 0; }
"""

TEAM = [("محمود محمد حمدي", "224101560"), ("يوسف محمود صلاح", "224101567"), ("محمد إبراهيم رضوان", "224101610")]


def render() -> str:
    body = ['<div class="cover"><div class="t1">CryptoLab</div>'
            '<div class="t2">شرح المشروع كامل من A لـ Z</div>'
            '<div class="t3">الكود الحقيقي من ملفات المشروع، وتحت كل جزء شرحه بالعربي<br>'
            'مادة Security of Information Systems</div><table><tr><th>الاسم</th><th>ID</th></tr>'
            + "".join(f"<tr><td>{n}</td><td>{i}</td></tr>" for n, i in TEAM) + "</table></div>"]
    body.append('<h1>الفهرس</h1><ol class="toc">' + "".join(f"<li>{html.escape(t)}</li>" for t, _, _ in PARTS)
                + "</ol>")
    for title, intro, units in PARTS:
        body.append(f"<h1>{html.escape(title)}</h1>")
        if intro:
            body.append(md(intro))
        for path, whats, text, _label in units:
            names = ", ".join(w if isinstance(w, str) else w[0].split("=")[0].strip() for w in whats) \
                if whats != [None] else "الملف كامل"
            blocks = "".join(code_html(path, w) for w in whats)
            body.append(f'<div class="unit"><div class="codehead">{html.escape(path)}  —  '
                        f'{html.escape(names)}</div>{blocks}'
                        f'<div class="explain"><div class="label">الشرح</div>{md(text)}</div></div>')
    # markdown-style tables in intros
    doc = "\n".join(body)
    return (f'<!doctype html><html lang="ar" dir="rtl"><head><meta charset="utf-8">'
            f'<title>CryptoLab - شرح المشروع</title><style>{FORMATTER_CSS}\n{CSS}</style></head>'
            f'<body>{doc}</body></html>')


def md_tables(text: str) -> str:
    """Convert simple |a|b| markdown tables (used in the AES intro) to HTML."""
    def conv(m):
        rows = [r.strip().strip("|").split("|") for r in m.group(0).strip().splitlines()]
        rows = [r for r in rows if not set("".join(r).strip()) <= set("-: ")]
        head = "".join(f"<th>{inline(c.strip())}</th>" for c in rows[0])
        body = "".join("<tr>" + "".join(f"<td>{inline(c.strip())}</td>" for c in r) + "</tr>" for r in rows[1:])
        return f"<table><tr>{head}</tr>{body}</table>"
    return re.sub(r"(?m)(^\|.*\|\s*$\n?)+", conv, text)


def main():
    for i, (t, intro, units) in enumerate(PARTS):
        PARTS[i] = (t, md_tables(intro), units)
    html_text = render()
    OUT_HTML.write_text(html_text, encoding="utf-8")
    subprocess.run([EDGE, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                    "--run-all-compositor-stages-before-draw", "--virtual-time-budget=4000",
                    f"--print-to-pdf={OUT_PDF}", OUT_HTML.as_uri()],
                   check=True, capture_output=True, timeout=180)
    print("saved", OUT_PDF)


if __name__ == "__main__":
    main()
