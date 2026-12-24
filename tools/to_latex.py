#!/usr/bin/env python3
"""Convert the Pandoc Markdown in text/ to one LaTeX document, latex/rituale.tex.

The Markdown is not changed.  Pandoc reads it; this script writes the LaTeX from
Pandoc's syntax tree, and wraps it with \\DocumentMetadata, the class and \\input of
the preamble (latex/rituale-preamble.tex, which is written by hand).

* The title page and its blank leaves (pdf 1-3) and the last leaf (pdf 646) are left out.
* The page numbers of references are those of the new edition (\\pageref): they stand
  after the words of the reference, and in the indices in the place of the
  "Tit. VI cap. 4" of the Markdown.
* Headings printed in capitals are set in capitals and lower case; the words that keep
  a capital are those that have one in the running text of the book.
* Words sung are printed with their notes, engraved by GregorioTeX from latex/chant/*.gabc;
  the words are also the alternative text of the score.
* The original's page numbers appear only in comments.

Usage: python3 tools/to_latex.py
"""
import collections, glob, json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES = sorted(glob.glob(ROOT + '/text/[01][0-9]-*.md'))
OUT = ROOT + '/latex/rituale.tex'
def initial(n):
    """Chants with their mode at the head begin with an initial, as do the
    litany and the Te Deum, which have a woodcut one in the original."""
    return int('\nannotation:' in open(f'{ROOT}/latex/chant/{n}.gabc').read() or n in ('0324-1', '0469-1-2'))

# ---------------------------------------------------------------- source
src = []
for f in FILES:
    s = open(f, encoding='utf8').read()
    if f.endswith('00-praefatio.md'): s = s[s.index('<!-- pdf 4 '):]
    if f.endswith('15-supplementum.md'): s = re.sub(r'::: center\n<!-- pdf 646 .*', '', s, flags=re.S)
    src.append(s)
MD = '\n\n'.join(src)
AST = json.loads(subprocess.run(['pandoc', '-f', 'markdown-smart-implicit_figures', '-t', 'json'], input=MD,
                                capture_output=True, text=True, check=True).stdout)

def walk(x, fn):
    if isinstance(x, dict):
        fn(x)
        for v in x.values(): walk(v, fn)
    elif isinstance(x, list):
        for v in x: walk(v, fn)

TARGETS, IDS = set(), set()
def _collect(e):
    if e.get('t') == 'Link': TARGETS.add(e['c'][2][0].split('#')[-1])
    if e.get('t') in ('Span', 'Div'): IDS.add(e['c'][0][0])
walk(AST['blocks'], _collect)
assert TARGETS <= IDS, sorted(TARGETS - IDS)[:10]

def text(x):
    """Plain text of inlines."""
    out = []
    for e in x:
        t = e['t']
        if t == 'Str': out.append(e['c'])
        elif t in ('Space', 'SoftBreak', 'LineBreak'): out.append(' ')
        elif t in ('Emph', 'Strong', 'Superscript'): out.append(text(e['c']))
        elif t in ('Span', 'Link'): out.append(text(e['c'][1]))
    return ''.join(out)
def cls(e): return e['c'][0][1] if e['t'] == 'Span' else []
def blank(e): return e['t'] in ('Space', 'SoftBreak', 'RawInline') or (e['t'] == 'Span' and not e['c'][1])

# ---------------------------------------------------------------- inlines
ESC = {'\\': r'\textbackslash{}', '{': r'\{', '}': r'\}', '#': r'\#', '%': r'\%', '&': r'\&', '_': r'\_', '$': r'\$',
       '^': r'\textasciicircum{}', '~': r'\textasciitilde{}',
       '℣': r'\versiculum{}', '℟': r'\responsum{}', '✠': r'\crux{✠}', '✚': r'\crux{☩}', '☩': r'\crux{☩}', '☨': r'\crux{☨}'}
def esc(s): return ''.join(ESC.get(c, c) for c in s)
def anchor(i): return r'\anchor{%s}' % i if i in TARGETS else ''
def comment(s):
    m = re.match(r'<!-- pdf (\d+) \([^)]*\) = (p\. .*?) -->', s)
    return f'% pdf {m[1]} = {m[2]}\n' if m else ''

class Ctx: red = False; index = False; paren = False
C = Ctx()

def inl(x, red=False):
    out = []; i = 0
    while i < len(x):
        e = x[i]; t = e['t']
        if t == 'Str':
            s = e['c']; out.append(esc(s))
            for ch in s:
                if ch == '(': C.paren = True
                if ch == ')': C.paren = False
        elif t in ('Space', 'SoftBreak'):
            # ℣. and ℟. stay with what follows them
            out.append('~' if out and re.search(r'(versiculum|responsum)\{\}[.:]$', out[-1]) else ' ')
        elif t == 'LineBreak': out.append('\\\\\n')
        elif t == 'Emph': out.append(r'\emph{' + inl(e['c'], red) + '}')
        elif t == 'Strong': out.append(r'\textbf{' + inl(e['c'], red) + '}')
        elif t == 'Superscript': out.append(r'\textsuperscript{' + inl(e['c'], red) + '}')
        elif t == 'RawInline': out.append(comment(e['c'][1]))
        elif t == 'Note': out.append(r'\footnote{' + '\\par '.join(inl(b['c']) for b in e['c']).strip() + '}')
        elif t == 'Span':
            (i_, cl, _), c = e['c']; out.append(anchor(i_))
            if c:
                k = cl[0] if cl else ''
                if k in ('rubric', 'occasion', 'mode', 'antiphon', 'responsory', 'hymn', 'oration'):
                    if red: out.append(inl(c, red))
                    else:
                        n = len(text(c)); body = inl(c, True)
                        out.append((r'\rubri{' if n <= 12 or k not in ('rubric', 'occasion') else r'\rubrica{') + body + '}')
                elif k == 'formula': out.append((r'\nigrum{' if red else '{') + inl(c) + '}')
                elif k == 'lettrine': out.append(r'\initialis{' + inl(c) + '}')
                elif k == 'num': out.append(r'\numerus{' + inl(c) + '}'); i += 1 if i + 1 < len(x) and blank(x[i+1]) and x[i+1]['t'] == 'Space' else 0
                elif k in ('reserved', 'approval', 'canticle', 'psalm'): out.append(inl(c, red))
                elif k: raise ValueError(k)
                else: out.append(inl(c, red))
        elif t == 'Link':
            i_ = e['c'][2][0].split('#')[-1]; out.append(r'\xref{%s}{' % i_ + inl(e['c'][1]) + '}')
            n = x[i+1] if i + 1 < len(x) else None
            if n and n['t'] == 'RawInline' and 'orig. pag.' in n['c'][1]:
                out.append((r' \pgrefin{' if C.paren else r' \pgref{') + i_ + '}'); i += 1
        else: raise ValueError(t)
        i += 1
    return ''.join(out)

def strip_red(x):
    """If the paragraph is one rubric (anchors and comments aside), its content."""
    core = [e for e in x if not blank(e)]
    if core and all(e['t'] == 'Span' and 'rubric' in cls(e) for e in core):
        return [f for e in x for f in ([dict(t='Span', c=[[e['c'][0][0], [], []], []])] + e['c'][1] if 'rubric' in cls(e) else [e])]

def lines(x):
    out = [[]]
    for e in x:
        if e['t'] == 'LineBreak': out.append([])
        else: out[-1].append(e)
    return [l for l in out if text(l).strip() or any(e['t'] == 'Span' for e in l)]

FREE = [False]      # after a heading or "Orémus" (no break allowed there)
def opening(x, red=False):
    """A paragraph or line; an initial at its start becomes a lettrine.  -> (tex, has_lettrine)"""
    pre = []; num = None; i = 0
    while i < len(x):
        e = x[i]
        if 'num' in cls(e): num = e; pre.append(anchor(e['c'][0][0]))
        elif 'lettrine' in cls(e):
            L = text(e['c'][1]); rest = x[i+1:]; w = ''
            pre.append(anchor(e['c'][0][0]))
            o = f'ante={{\\numerus{{{inl(num["c"][1])}}}}}' if num else ''
            return ''.join(pre) + ('' if FREE[0] else '\\initium') + (r'\lettrine[%s]' % o if o else r'\lettrine') + '{%s}{}' % esc(L) + inl(rest, red), True
        elif blank(e): pre.append(inl([e]) if e['t'] != 'Space' else '')
        else: break
        i += 1
    return inl(x, red), False

# ---------------------------------------------------------------- headings
bare = collections.Counter(re.findall(r'\w+(?![\w.])', MD.lower())); body_words = collections.Counter(); caps = collections.Counter()
def _lex(b):
    if b.get('t') == 'Para':
        w = text([e for e in b['c'] if 'lettrine' not in cls(e)]).split(); 
        for a, c in zip(w, w[1:]):
            c = c.strip('.,;:()?!'); 
            if a[-1] in '.:?!℣℟' and not re.match(r'(S|SS|B|BB|D|Dr|Ps|cap|Tit)\.$', a) or len(c) < 2 or c.isupper(): continue
            body_words[c.lower()] += 1; caps[c.lower()] += c[0].isupper()
def _lexblocks(bl):
    for b in bl:
        if b['t'] == 'Div':
            if 'heading' not in b['c'][0][1]: _lexblocks(b['c'][1])
        else: _lex(b)
_lexblocks(AST['blocks'])
# words that the running text does not settle
CAPITAL = set('''sacramenti sacramentum sacramentorum sacramento eucharistiæ eucharistia baptismi baptismo baptismum pænitentiæ
 matrimonii matrimonio matrimonium extremæ unctionis confirmationis confirmatione missa missæ missarum ordinis ritualis rituale
 romanum romani romana joseph antonii francisci purificationis palmarum rogationum corporis christi laudes laudibus vesperas
 vesperis matutinum nocturno paschæ paschali pentecostes adventu nativitatem nativitatis epiphaniæ zachariæ athanasianum
 magnificat benedictus sacerdote sacerdotis papæ papa pauli pii pontificum pontificis apostolica apostolicæ apostolico
 ratisbonensis antonius paulus deus dei domini dominum domino mariæ maria virginis virgine beatæ sancti sanctæ sanctorum'''.split())
PROPER = set('''carmelo ap mart conf virg ep abb americæ septentrionalis fœderatæ aquinatis archangeli assis michaelis ferrerii
 nonnati paula paulo lauretanæ pii pascha auxilium christianorum mercede consilio bono faith soul departing romanus joseph'''.split())
def is_roman(w): return bool(w) and re.fullmatch(r'M*(CM|CD|D?C{0,3})(XC|XL|L?X{0,3})(IX|IV|V?I{0,3})', w) is not None
def titling(s):
    out = []; first = True
    for w in re.split(r'(\s+|-)', s):
        core = re.sub(r'[^\w]', '', w)
        if len(core) > 1 and core.isupper() and not is_roman(core) and not re.search(r'\w\.\w', w) and not re.fullmatch(r'\W*(SS|PP|FF|BB)\.?\W*', w):
            l = core.lower(); n = body_words[l]
            cap = first or re.search(r'\bS\S?\.\s*$', ''.join(out)) or l in PROPER or (caps[l] / n > .5 if n >= 2 else l in CAPITAL)
            w = w.lower()
            if cap: w = re.sub(r'[^\W\d]', lambda m: m[0].upper(), w, count=1)
        elif core.isupper() and len(core) == 1 and not first and core in 'AE' and not w.endswith('.') and s.isupper(): w = w.lower()
        if core: first = False
        out.append(w)
    return ''.join(out)
def title_inl(x):
    """Inlines with their words in titling case (each string by itself, first word of the line capital)."""
    whole = text(x); new = titling(whole).split(); k = 0
    assert len(new) == len(whole.split()), (whole, new)
    toks = []
    def rec(l):
        for e in l:
            if e['t'] == 'Str': toks.append(e)
            elif e['t'] in ('Emph', 'Superscript'): rec(e['c'])
            elif e['t'] in ('Span', 'Link'): rec(e['c'][1])
    rec(x)
    pos = 0; s2 = titling(whole)
    for e in toks:
        n = len(e['c']); pos = whole.index(e['c'], pos); e['c'] = s2[pos:pos+n]; pos += n
    return x

INST = dict(part='part', titulus='titulus', section='section', hour='hour', nocturn='nocturn', psalm='psalm', canticle='psalm', hymn='psalm')
class Run: book = 'Rituale Romanum'; tit = ''; cap = ''; topic = ''; hour = ''
R = Run()
def esc_plain(s): return esc(s).replace(r'\versiculum{}', '℣').replace(r'\responsum{}', '℟')
def marks():
    l = R.book + (': ' + R.part if R.book == 'Appendix' and R.part and R.part[:8] != 'Appendix' else '') + (', ' if R.tit else '') + ' '.join(x for x in (R.tit, R.cap) if x)
    r = (R.topic or R.book) + (': ' + R.hour if R.hour else '')
    return r'\ritmarks{%s}{%s}' % (esc_plain(l), esc_plain(r)) + '\n'

def heading(div):
    """The lines of one heading, grouped into template headings."""
    ls = []
    for p in div:
        if p['t'] == 'RawBlock': continue
        x = p['c']; ks = [cls(e)[0] for e in x if e['t'] == 'Span' and e['c'][1] and cls(e)]
        ls.append((ks or ['plain'], x))
    G = []                                           # [kind, number line, main lines, sub lines]
    for ks, x in ls:
        k = ks[0]; g = G[-1] if G else None
        if k == 'part' and g and g[0] == 'part': g[3].append(('subpart', x)); continue
        if k in ('subtitle', 'approval', 'citation', 'occasion', 'edition', 'rubric') and g:
            g[3].append(({'edition': 'subtitle', 'rubric': 'occasion'}.get(k, k), x)); continue
        if k == 'oration' and g: g[3].append(('subtitle', x)); continue
        if k in ('caput', 'item'): G.append(['title', x, None, [], k]); continue
        if k == 'title':
            if g and g[0] == 'title' and g[2] is None: g[2] = x; continue
            if g and g[0] == 'section' and re.fullmatch(r'[IVX]+\.?', text(g[2]).strip()): g[0] = 'title'; g[1] = g[2]; g[2] = x; continue
            G.append(['title', None, x, [], k]); continue
        G.append([INST.get(k, 'minor'), None, x, [], k])
    out = []
    for kind, num, main, sub, k in G:
        if main is None: main, num = num, None        # a number alone
        if kind == 'minor' and k == 'approval':
            out.append('{\\centering\\ritline{approval}{' + inl(main) + '}\\par}\n'); continue
        pre = []
        for e in [e for l in [num, main] + [s[1] for s in sub] if l for e in l]: pass
        body = []; plain = []
        def line(x, style=None):
            ids = []; segs = []
            for e in x:
                if e['t'] == 'Span':
                    ids.append(e['c'][0][0])
                    if e['c'][1]: segs.append((cls(e)[0] if cls(e) else '', [e]))
                elif blank(e) and e['t'] == 'RawInline': pre.append(comment(e['c'][1]))
                elif segs: segs[-1][1].append(e)
                elif not blank(e): segs.append(('', [e]))
            pre.extend(anchor(i) for i in ids)
            parts = []
            for n, (c, s) in enumerate(segs):
                s = [f for e in s for f in ([dict(t='Span', c=[['', [], []], e['c'][1]])] if e['t'] == 'Span' else [e])]
                title_inl(s); t = inl(s).strip(); p = re.sub(r'\s+', ' ', text(s)).strip()
                if re.search(r'\w{4,}\.$', t) and bare[t.split()[-1].strip('.').lower()] > 1 and t.split()[-1].strip('.').lower() not in PROPER and not style in ('approval', 'citation'): t = t[:-1]; p = p[:-1]
                st = style if n == 0 or style in ('approval', 'citation') else None
                if c in ('citation', 'occasion', 'rubric') and not style: st = {'rubric': 'occasion'}.get(c, c)
                parts.append(r'\ritline{%s}{%s}' % (st, t) if st else t); plain.append(p) if style not in ('approval', 'citation') and c not in ('citation', 'rubric') else None
            return r'\quad '.join(parts)
        if num: body.append(line(num, 'number'))
        body.append(line(main))
        mainplain = plain[-1] if plain else ''
        for st, x in sub: body.append(line(x, st))
        bm = ' '.join(plain).strip()
        numtext = titling(text(num)).strip() if num else ''
        # running heads
        whole = ' '.join(plain[1 if num else 0:])
        if k == 'part' :
            if not (R.book == 'Rituale Romanum' and R.tit and whole.startswith('Benedictiones')): R.tit = ''
            R.cap = R.hour = ''; R.topic = whole; R.part = whole
        elif k == 'titulus': R.book = 'Rituale Romanum'; R.tit = 'Tit. ' + bm.split()[-1]; R.cap = R.topic = R.hour = ''
        elif kind == 'title':
            R.topic = whole; R.hour = ''
            if k == 'caput': R.cap = 'cap. ' + numtext.split()[-1] if R.tit else numtext
        elif k == 'hour': R.hour = mainplain
        elif k == 'nocturn': R.hour = R.hour.split(',')[0] + ', ' + re.sub(r'^In ', '', mainplain)
        elif k == 'section' and R.index: R.topic = R.book
        out.append(''.join(p for p in pre if p.startswith('%')) + r'\rithead{%s}{bookmark={%s}}{' % (kind, esc_plain(bm).replace(',', '{,}').replace('=', '{=}'))
                   + ''.join(p for p in pre if not p.startswith('%')) + '\\\\\n'.join(body) + '}\n'
                   + (marks() if kind in ('part', 'titulus', 'title', 'hour', 'nocturn') else ''))
    return ''.join(out)
R.index = False; R.part = ''

# ---------------------------------------------------------------- blocks
RESP = re.compile(r'^(.*[,.:;)]) ((?:ora|oráte|líb|líbera|miserére|parce|exáudi|intercédite|te rogámus|ora pro)\b[^,:;]*(?:, (?:Dómine|audi nos))?[.,;]?)$')
def split_line(l):
    """A petition and its response, or None."""
    t = text(l).strip(); m = RESP.match(re.sub(r'\s+', ' ', t))
    if not m or len(m[2]) > 32: return None
    n = len(m[1]); i = 0; pos = len(re.match(r'\s*', text(l))[0])
    for i, e in enumerate(l):
        pos_e = len(text(l[:i]).lstrip())
        if e['t'] in ('Space', 'SoftBreak') and pos_e == n: return l[:i], l[i+1:]
    return None

# words that Latin does not have (so no "die", "is", "et")
GERMAN, ENGLISH, FRENCH = (set(w.split()) for w in (
    'und der ich ist mit euch dich das zu du ihr diese diesen', 'the and of you to with thee', 'je vous le mon votre des pour qui'))
def language(t):
    m = re.match(r'\W*(Anglice|Germanice|Gallice|Antw)\b', t)
    if m: return {'Anglice': 'english', 'Gallice': 'french'}.get(m[1], 'ngerman')
    w = re.findall(r'\w+', t.lower())
    if len(w) < 4: return None
    s = {n: sum(x in L for x in w) / len(w) for n, L in (('ngerman', GERMAN), ('english', ENGLISH), ('french', FRENCH))}
    b = max(s, key=s.get)
    return b if s[b] > .1 and len(set(w) & {'ngerman': GERMAN, 'english': ENGLISH, 'french': FRENCH}[b]) > 1 else None

def verses(ls, heading_before, red=False):
    n = len(ls); lit = [split_line(l) for l in ls]; nl = sum(map(bool, lit)); star = sum('*' in text(l) for l in ls)
    two = (n >= 8 and nl > n / 2) or (n >= 3 and star >= n * .6 and (heading_before or n >= 6))
    out = []
    for i, l in enumerate(ls):
        if lit[i] and nl > n / 2 and nl >= 5:
            a, b = lit[i]; has = False
            if i == 0: s, has = opening(a, red)
            else: s = inl(a, red)
            out.append((s + ' ' + inl(b, red) if has else r'\litline{%s}{%s}' % (s.strip(), inl(b, red).strip())) + '\n')
            continue
        s, has = opening(l, red) if i == 0 else (inl(l, red), False)
        if has: out.append(s.strip() + '\\lettrineguard\n'); continue
        out.append(r'\versline ' + s.strip() + '\\par' + ('\\nopagebreak[3]' if n <= 10 and i < n - 1 and not two else '') + '\n')
    env = 'psalmus' if two else 'versus'
    return '\\begin{%s}\n%s\\end{%s}\n' % (env, ''.join(out), env)

LABEL_OVER = re.compile(r'^(\d )?Antiphona$|^Ad .*Antiphon')
# words that the original prints below or beside the staves, not in them: (words in the staves, end)
AFTER = {'0301-1-3': 'Hosánna pium.', '0301-4-6': 'benedícte, venis.', '0302-1-3': 'ecce tibi.', '0302-6-8': 'cuncta placent.',
         '0324-1': 'Te Deum laudámus: *', '0399-1': 'Aspérges me, *', '0400-1': 'Vidi aquam *',
         '0471-1': 'Propítius esto, parce nobis, Dómine.', '0301-7-8': 'cuncta creáta simul.', '0302-4-5': 'ecce melos.'}
used_after = set()
def chant(div):
    imgs = []; words = []; pre = ''
    for b in div:
        if b['t'] == 'RawBlock': pre += comment(b['c'][1]); continue
        for e in b['c']:
            if e['t'] == 'Image': imgs.append(os.path.basename(e['c'][2][0])[:-4])
            elif e['t'] == 'RawInline': pre += comment(e['c'][1])
            else: words.append(e)
        words.append(dict(t='LineBreak'))
    while words and words[-1]['t'] == 'LineBreak': words.pop()
    while words and (words[0]['t'] in ('LineBreak', 'Space', 'SoftBreak')): words.pop(0)
    def ids(e):
        nonlocal pre
        if e.get('t') == 'Span': pre += anchor(e['c'][0][0])
    walk(words, ids); out = pre
    for i, e in enumerate(words):
        if e['t'] == 'Span' and e['c'][1]:
            if LABEL_OVER.match(text(e['c'][1])) and 'antiphon' in cls(e):
                out += r'\supracantum{' + esc(text(e['c'][1])) + '}\n'; words = words[i+1:]
            break
    rest = ''
    if imgs[0] == '0166-2':
        out += r'\supracantum{\hspace*{.4\linewidth}Chorus prosequitur:}' + '\n'
        words = [e for e in words if 'rubric' not in cls(e)]
    if imgs[0] in AFTER:
        end = AFTER[imgs[0]]; used_after.add(imgs[0])
        for i in range(len(words) + 1):
            if re.sub(r'\s+', ' ', text(words[:i])).strip().endswith(end): break
        else: raise ValueError(imgs)
        tail = words[i:]; words = words[:i]
        while tail and tail[0]['t'] in ('Space', 'LineBreak', 'SoftBreak'): tail.pop(0)
        L = lines(tail); rest = verses(L, False) if len(L) > 1 or '℟' in text(tail) else '\\noindent ' + inl(tail) + '\n\n'
    alt = re.sub(r'\s+', ' ', text(words)).strip()
    alt = ''.join({'{': '', '}': '', '%': '', '#': '', '\\': '', '&': 'et'}.get(c, c) for c in alt)
    # the gabc file has the name of the first cutting and holds all of them
    out += r'\cantus{%s}{%d}{%s}' % (imgs[0], initial(imgs[0]), alt) + '\n'
    return out + rest

LOCATOR = re.compile(r'^(Tit\.|App\.|Suppl|Præf|Tit)')
def index_item(blocks):
    x = [e for b in blocks if b['t'] != 'RawBlock' for e in b['c']]; pages = []; pre = ''.join(comment(b['c'][1]) for b in blocks if b['t'] == 'RawBlock')
    i = 0; keep = []
    while i < len(x):
        e = x[i]
        if e['t'] == 'RawInline': pre += comment(e['c'][1])
        elif e['t'] == 'Link':
            t = e['c'][2][0].split('#')[-1]
            if not LOCATOR.match(text(e['c'][1])): keep.append(e)
            pages.append(r'\xref{%s}{\pageref*{%s}}' % (t, t))
        else: keep.append(e)
        i += 1
    s = inl(keep).strip()
    s = re.sub(r'[\s;:,]+$', '', s); s = re.sub(r':(\s*;)*$', '', s).strip()
    return pre + r'\indexitem{%s}{%s}' % (s, ', '.join(pages)) + '\n'

def images(e):
    src_ = os.path.basename(e['c'][2][0]); alt = esc_plain(text(e['c'][1]))
    if src_.startswith('plate'): return r'\tabula{%s}{%s}' % (src_, alt) + '\n'
    if src_.startswith('head'): return r'\caputpaginae{%s}{%s}' % (src_, alt) + '\n'
    return r'\insigne{%s}{%s}' % (src_, alt) + '\n'

def dialogue(b): return bool(re.search(r'[℣℟✠]|Orémus', text(b)))
def instructive(blocks):
    """Chapters that only instruct are set in the smaller type."""
    flat = []
    for b in blocks:
        if b['t'] == 'Div' and 'heading' in b['c'][0][1]:
            ks = [cls(e)[0] for p in b['c'][1] if p['t'] == 'Para' for e in p['c'] if cls(e)]
            if set(ks) & {'titulus', 'caput', 'title', 'item', 'part'}: flat.append([])
        elif flat: flat[-1].append(b)
        else: flat.append([b])
        b['ch'] = len(flat)
    ok = {}
    for n, ch in enumerate(flat, 1):
        ps = [b['c'] for b in ch if b['t'] == 'Para' and text(b['c']).strip()]
        num = sum(any('num' in cls(e) for e in p) for p in ps)
        ok[n] = bool(ps) and num >= len(ps) * .25 and num > 0 and not any(strip_red(p) or dialogue(p) for p in ps) and all(b['t'] != 'Div' for b in ch)
    return ok

def convert(blocks):
    ok = instructive(blocks); out = []; after_head = None; small = False
    def setsmall(v):
        nonlocal small
        if v != small: out.append('\\begin{instructiones}\n' if v else '\\end{instructiones}\n'); small = v
    lang = None
    def setlang(l):
        nonlocal lang
        if l != lang:
            if lang: out.append('\\end{vernacula}\n')
            if l: out.append('\\begin{vernacula}{%s}\n' % l)
            lang = l
    for bi, b in enumerate(blocks):
        t = b['t']; C.paren = False; FREE[0] = bool(after_head)
        if t == 'RawBlock': out.append(comment(b['c'][1])); continue
        if t == 'Div':
            (i_, cl, _), c = b['c']; setsmall(False); setlang(None)
            if 'heading' in cl:
                keys = [cls(e)[0] for p in c if p['t'] == 'Para' for e in p['c'] if cls(e)]
                ids = [e['c'][0][0] for p in c if p['t'] == 'Para' for e in p['c'] if e['t'] == 'Span']
                if 'indices' in ids: R.index = True; R.book = 'Indices'
                elif 'supplementum' in ' '.join(ids) or any(i.startswith('suppl') for i in ids) and 'part' in keys: R.book = 'Supplementum'; R.index = False
                elif any(re.match('app(endix)?(-|$)', i) for i in ids) and R.book != 'Appendix': R.book = 'Appendix'; R.tit = R.cap = ''
                out.append(heading(c)); after_head = keys; continue
            if 'chant' in cl: out.append(chant(c))
            elif 'vernacula' in cl:
                out.append('\\begin{interpretationes}\n')
                cur = None
                for p in c:
                    for l in lines(p['c']):
                        g = language(text(l)) or cur
                        m = re.search(r'(Angl|Germ|Gall)ice', text(l))
                        if m: g = {'Angl': 'english', 'Germ': 'ngerman', 'Gall': 'french'}[m[1]]
                        cur = g; out.append('\\begin{vernacula}{%s}' % (g or 'latin') + inl(l).strip() + '\\end{vernacula}\n')
                out.append('\\end{interpretationes}\n')
            elif cl[0] in ('center', 'right'):
                out.append('\\begin{rit%s}\n%s\n\\end{rit%s}\n' % (cl[0], '\n\n'.join(inl(p['c']) for p in c if p['t'] == 'Para'), cl[0]))
            else: raise ValueError(cl)
            after_head = None; continue
        if t == 'HorizontalRule': setsmall(False); setlang(None); out.append('\\separator\n'); continue
        if t == 'BulletList':
            setsmall(False)
            for it in b['c']: out.append(index_item(it))
            continue
        if t != 'Para': raise ValueError(t)
        x = b['c']
        im = [e for e in x if e['t'] == 'Image']
        if im:
            for e in im: out.append(images(e))
            r = [e for e in x if e['t'] != 'Image']; s = inl(r).strip()
            if s: out.append(s + '\n')
            continue
        if not text(x).strip(): out.append(inl(x)); continue
        # Orémus ... Oratio
        core = [e for e in x if not blank(e)]; last = core[-1]
        if 'oration' in cls(last) and len(text(core[:-1])) < 60:
            setsmall(False); k = x.index(last)
            head = x[:k]; mid = next((i for i, e in enumerate(head) if 'rubric' in cls(e)), None) if text(head).startswith('Orém') or 'Orémus' in text(head) else None
            a, m = (head[:mid], head[mid:]) if mid is not None else (head, [])
            out.append(r'\oremus{%s}{%s}{%s}' % (inl(a).strip(), inl([e for e in m if e['t'] != 'Space'], False).strip(), inl(last['c'][1]) + ''.join(inl([e]) for e in x[k+1:] if e['t'] != 'Space')) + '\n'); after_head = ['oremus']; continue
        red = strip_red(x); y = red or x; ls = lines(y)
        setlang(language(text(x)))
        if len(ls) > 1:
            setsmall(False)
            s = verses(ls, bool(after_head and set(after_head) & {'psalm', 'canticle', 'hymn'}), bool(red))
            out.append('\\begin{rubricae}\n' + s + '\\end{rubricae}\n' if red else s)
        else:
            setsmall(ok[b['ch']] and not red)
            s, has = opening(y, bool(red)); s = s.strip()
            tail = '\\lettrineguard\n\n' if has else '\n\n'
            if has: s = '\\noindent ' * 0 + s
            out.append('\\begin{rubricae}\n' + s + tail.rstrip('\n') + '\n\\end{rubricae}\n' if red else s + tail)
        after_head = None
    setsmall(False); setlang(None)
    assert used_after == set(AFTER)
    return ''.join(out)

def cohere(body):
    """a paragraph that ends with a colon stays with what it introduces"""
    vis = lambda s: re.sub(r'\\[A-Za-z]+\*?|[{}~]', '', re.sub(r'\\(anchor|label|xref|pgref|fontsize)\{[^}]*\}|(?<!\\)%.*', '', s)).strip()
    quiet = re.compile(r'\s*(%.*)?$|\\(end|begin)\{(vernacula|rubricae)\}(\{\w+\})?$|\\par$')
    L = body.split('\n'); n = len(L); need = {}      # paragraph's first line -> (lines, last line)
    def lines_of(s): return -(-len(vis(s)) // 60)
    depth = []; d = 0                             # braces open at the start of each line
    for l in L: depth.append(d); m = re.sub(r'\\\\.|(?<!\\\\)%.*', '', l); d += m.count('{') - m.count('}')
    env = []; i = 0; B = []                       # B: (first, last) of plain paragraphs
    for k, l in enumerate(L):
        m = re.match(r'\\(begin|end)\{(\w+)\}', l)
        if m and m[2] in ('psalmus', 'versus', 'interpretationes', 'tabular', 'ritcenter', 'ritright'):
            env.append(m[2]) if m[1] == 'begin' else env and env.pop()
        if env or depth[k] or not vis(l) or l.startswith(('\\ritmarks', '\\versline', '\\rithead', '\\ritline', '\\cantus', '\\oremus', '\\indexitem', '\\tabula', '\\begin', '\\end')): continue
        if B and B[-1][1] == k - 1 and not quiet.match(L[k - 1]): B[-1][1] = k
        else: B.append([k, k])
    start = {a: b for a, b in B}
    def follows(k):
        """(first line after k that prints, lines it needs)"""
        while k < n and quiet.match(L[k]) : k += 1
        l = L[k] if k < n else ''
        if l.startswith('\\rithead'): return k, {'psalm': 6, 'minor': 6}.get(re.match(r'\\rithead\{(\w+)', l)[1], 9)
        if l.startswith(('\\cantus', '\\supracantum')): return k, 6
        if '\\oremus' in l: return k, 6
        if '\\lettrine' in l: return k, 4
        if '\\separator' in l or '\\tabula' in l or '\\caputpaginae' in l or not l: return k, 0
        return k, min(2, max(1, lines_of(l)))
    out = {}
    for a, b in reversed(B):
        t = vis('\n'.join(L[a:b + 1]))
        k, m = follows(b + 1)
        ahead = t.endswith('.') and (L[a].startswith('\\rubrica') or L[a - 1].startswith('\\begin{rubricae') or L[b + 1:b + 2] == ['\\end{rubricae}']) \
            and re.search(r'(sequen|dic[aiu]|cant[aeu]|recit|subju|add[iu]|benedic)[^.]*\.$', t) and re.match(r'\\(oremus|cantus|supracantum|initium)', L[k] if k < n else '')
        ahead = ahead or t.endswith('.') and re.search(r'sequen[^.]*\.$', t) and k < n and L[k].startswith('\\rithead{psalm}')
        ahead = ahead or L[a - 1].startswith('\\begin{rubricae') and re.search(r'(dic|can|recit)\w*$', t) and m
        if not (t.endswith(':') or ahead): continue
        if not m: continue
        if k in need: m = need[k]
        size = lines_of(' '.join(L[a:b + 1]))      # a long one may itself be divided
        need[a] = size + m if size < 5 else 4; out[a] = b, k
    for a, (b, k) in out.items():
        own = re.search(r'\\(initium|oremus|rithead|supracantum)', ' '.join(L[k:k + 2]) if L[k].startswith('\\begin{versus}') else L[k]) or k in need
        c = a
        while c and re.match(r'\\begin\{(rubricae|vernacula)', L[c - 1]): c -= 1
        w = need[a]
        while True:                               # a heading above belongs to it
            h = c - 1
            while h > 0 and (quiet.match(L[h]) or L[h].startswith('\\ritmarks')): h -= 1
            while h > 0 and depth[h]: h -= 1
            if not L[h].startswith('\\rithead'): break
            c = h; w += 5
        L[c] = '\\cohaeret{%d}%%\n' % min(w, 24) + L[c]
        e = b + 1 if b + 1 < n and L[b + 1] == '\\end{rubricae}' else b
        L[e] += '\n\\sequitur' + ('' if own else '*')
    print(len(out), 'paragraphs kept with what follows')
    return '\n'.join(L)

if __name__ == '__main__':
    body = cohere(convert(AST['blocks']))
    one = '\nDe iis quæ in administratione Sacramentorum generaliter servanda sunt}'; assert body.count(one) == 1
    body = body.replace(one, one.replace('generaliter servanda sunt', 'generaliter~servanda~sunt'))
    main = '% pdf 9 = p. 1\n'; assert body.count(main) == 1       # Titulus I
    body = body.replace(main, '\\mainmatter\n' + main)
    have = set(re.findall(r'\\anchor\{([^}]*)\}', body)); assert TARGETS <= have, sorted(TARGETS - have)[:10]
    dup = [i for i, n in collections.Counter(re.findall(r'\\anchor\{([^}]*)\}', body)).items() if n > 1]; assert not dup, dup[:5]
    open(OUT, 'w', encoding='utf8').write(
        '% rituale.tex: written by tools/to_latex.py from text/*.md; do not edit.\n'
        '% Compile with LuaLaTeX (TeX Live 2025 or later), three times.\n'
        '\\DocumentMetadata{lang=la, pdfversion=2.0, pdfstandard=ua-2, tagging=on}\n'
        '\\documentclass[twoside]{book}\n\\input{rituale-preamble}\n\\begin{document}\n'
        '\\frontmatter\\pagenumbering{Roman}\n\\input{rituale-front}\n' + body + '\\end{document}\n')
    print(len(body), 'characters,', len(TARGETS), 'targets,', body.count('\\rithead'), 'headings,', body.count('\\pgref'), 'page references')
