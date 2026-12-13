"""Presentation-only localization for FreeForm Tools 3D.

Spanish source messages remain canonical; English is the default for other UI
languages. Technical diagnostics not yet in the catalog remain in Spanish.
No external dependency, network access, or translation of persistent CAD values.
"""
import json
import re
from functools import lru_cache
from pathlib import Path


@lru_cache(maxsize=1)
def language():
    """Use the selected UI language, not the numerical formatting locale."""
    code = ''
    try:
        import FreeCAD as App
        code = App.ParamGet('User parameter:BaseApp/Preferences/General').GetString('Language', '')
    except (ImportError, AttributeError, RuntimeError, TypeError):
        pass
    if not code or str(code).lower() in ('system', 'default', 'automatic', 'auto'):
        try:
            import FreeCADGui as Gui
            code = Gui.getLocale()
        except (ImportError, AttributeError, RuntimeError, TypeError):
            # Standalone kernel tests have no GUI locale; preserve source text.
            return 'es'
    code = str(code).strip().lower().replace('_', '-').replace('.', '-')
    return 'es' if code == 'es' or code.startswith(('es-', 'spanish', 'español', 'castellano')) else 'en'


_PRINTF = re.compile(r'%(?:\([^)]+\))?[#0+\-]*\d*(?:\.\d+)?[diouxXeEfFgGcrsa%]')
_BRACES = re.compile(r'\{(\d+)\}')


def _pattern(source, target):
    """Translate already rendered format strings without changing argument values."""
    token = _BRACES if _BRACES.search(source) else _PRINTF
    sm, tm = list(token.finditer(source)), list(token.finditer(target))
    if not sm or not tm:
        return None
    if token is _PRINTF:
        a = [m.group() for m in sm if m.group() != '%%']
        b = [m.group() for m in tm if m.group() != '%%']
        if a != b or not a:
            return None
    else:
        if sorted(m.group(1) for m in sm) != sorted(m.group(1) for m in tm):
            return None
    p = []
    cursor = 0
    ids = []
    for i, m in enumerate(sm):
        p.append(re.escape(source[cursor:m.start()]))
        if m.group() == '%%':
            p.append('%')
        else:
            key = int(m.group(1)) if token is _BRACES else len(ids)
            ids.append(key)
            if token is _PRINTF and m.group()[-1] in 'diouxXeEfFgG':
                p.append(r'([-+]?\s*(?:\d+(?:[.,]\d*)?|[.,]\d+)(?:[eE][-+]?\d+)?|[-+]?inf|nan)')
            else:
                p.append(r'([\s\S]*?)')
        cursor = m.end()
    p.append(re.escape(source[cursor:]))
    # Avoid templates with no literal content; those would match everything.
    if len(token.sub('', source).strip()) < 4:
        return None
    try:
        pattern = re.compile(''.join(p) + r'\Z')
    except re.error:
        return None
    def render(match):
        values = dict(zip(ids, match.groups()))
        next_index = 0
        def value(m):
            nonlocal next_index
            if m.group() == '%%':
                return '%'
            key = int(m.group(1)) if token is _BRACES else next_index
            next_index += 1
            return values[key]
        return token.sub(value, target)
    return pattern, render


@lru_cache(maxsize=1)
def _catalog():
    path = Path(__file__).resolve().parent / 'Resources' / 'translations' / 'en.json'
    try:
        entries = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}, (), (), ()
    patterns = []
    prefixes = []
    suffixes = []
    for source, target in sorted(entries.items(), key=lambda pair: -len(pair[0])):
        p = _pattern(source, target)
        if p:
            patterns.append(p)
        elif len(source.strip()) >= 5 and (source.endswith((': ', '\n', ' ')) or source in ('FFD directa: ', 'Retícula FFD: ')) and not source.startswith(' '):
            prefixes.append((source, target))
        elif source.startswith(' ') and len(source.strip()) > 10:
            suffixes.append((source, target))
    return entries, tuple(patterns), tuple(prefixes), tuple(suffixes)


def _english(value):
    entries, patterns, prefixes, suffixes = _catalog()
    if value in entries:
        return entries[value]
    for pattern, render in patterns:
        m = pattern.fullmatch(value)
        if m:
            return render(m)
    for s, t in suffixes:
        if value.endswith(s):
            return _english(value[:-len(s)]) + t
    for s, t in prefixes:
        if value.startswith(s):
            return t + _english(value[len(s):])
    # Kernel errors and combined status lines must keep their original details.
    if '\n' in value:
        return '\n'.join(_english(line) for line in value.split('\n'))
    return value


def text(value):
    """Translate display text only. Qt overloads accepting widgets stay intact."""
    if not isinstance(value, str) or not value or language() == 'es':
        return value
    return _english(value)


def texts(values):
    return [text(v) for v in values]


def add_choices(combo, values):
    """Display localized labels without using them as model enumeration values."""
    original = list(values)
    combo._fft3d_choice_values = tuple(original)
    combo.addItems(texts(original))


def choice(combo):
    canonical = getattr(combo, '_fft3d_choice_values', ())
    index = combo.currentIndex()
    return canonical[index] if 0 <= index < len(canonical) else combo.currentText()
