#!/usr/bin/env python3
"""Build text/*.md (Pandoc Markdown) from the compact page sources work/src/*.txt.

Notation (see work/CONVENTIONS.md):
  :file NAME          start output file text/NAME.md
  :prefix X           base for the ids of @item and of numbered paragraphs
  {{25}}              PDF page 25 begins here (may stand inside a word)
  @class text {#id}   heading line; consecutive lines form one heading block
  @@class             class of a further span on the same heading line ( | separated )
  <...>               rubric            ^Deus   lettrine on the next letter
  =...=               a sacramental form quoted within an instruction
  V/ R/               versicle, response    +   sign of the cross
  ~O ~OP              "Oratio" label (OP: with "In plurali pro pluribus")
  ~A ~D ~X ~K ~W ~WW ~OO ~G   recurring formulas (see MACRO)
  ~E                  heading "Exorcismus (In plurali pro pluribus)";  --- rule across the page
  {text|id|54}        cross-reference; 54 = page printed in the book (comment)
  {#id}               anchor
  !m 1-3              staves 1-3 of the current page (image); several such lines may follow
                      one another, and the words sung come after them   %(VIII G)  mode
  !img name alt       illustration images/name.png
  newline in a paragraph = line break
"""
import re, sys, glob, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROM = {'I':1,'V':5,'X':10}
def roman(s):
    n = 0
    for a, b in zip(s, s[1:]+' '):
        v = ROM[a]; n += -v if b in ROM and ROM[b] > v else v
    return n
MACRO = {
 'A': 'V/ Adjutórium nostrum in nómine Dómini.\nR/ Qui fecit cælum et terram.',
 'D': 'V/ Dóminus vobíscum.\nR/ Et cum spíritu tuo.',
 'X': 'V/ Dómine, exáudi oratiónem meam.\nR/ Et clamor meus ad te véniat.',
 'K': 'Kýrie, eléison. Christe, eléison. Kýrie, eléison.\nPater noster <secreto usque ad>\nV/ Et ne nos indúcas in tentatiónem.\nR/ Sed líbera nos a malo.',
 'W': '<Et aspergatur aqua benedicta.>', 'WW': '<Et aspergantur aqua benedicta.>',
 'OO': 'Orémus. ~O', 'G': 'Per Christum, Dóminum nostrum. R/ Amen.',
}
FRONT = {3:'III',4:'IV',5:'V',6:'VI',7:'VII',8:'VIII',1:'I',2:'II'}
def printed(pdf):
    if pdf <= 8: return 'f-'+FRONT[pdf]
    if pdf <= 618: return str(pdf-8)
    return 's-'+str(pdf-618)
def page_comment(pdf):
    pr = printed(pdf)
    lab = pr.replace('f-','').replace('s-','suppl. ')
    vol = f'rit-01.pdf p. {pdf}' if pdf <= 300 else f'rit-02.pdf p. {pdf-300}'
    return f'<!-- pdf {pdf} ({vol}) = p. {lab} -->[]{{#pg-{pr}}}'

class A:
    def __init__(s):
        s.out = {}; s.file = None; s.prefix = ''; s.page = 0; s.ids = {}; s.links = []; s.err = []; s.tit=''; s.loc = {}
        s.label = ''; s.staves = []; s.heads = []; s.idloc = {}; s.idpage = {}; s.idxlog = []
    def add(s, t): s.out[s.file].append(t)
    def reg(s, i):
        if i in s.ids: s.err.append(f'duplicate id {i} (pdf {s.page})')
        s.ids[i] = s.file; s.idpage[i] = printed(s.page)
        n = s.prefix[len(getattr(s, 'base', '~'))+1:] if s.prefix.startswith(getattr(s, 'base', '~')+'-') else ''
        s.idloc[i] = s.label + (f', {n}' if n else '')
    def inline(s, t):
        t = re.sub(r'(?<!!)\{\{(\d+)\}\}', s._page, t)
        t = t.replace('~OP', '<(In plurali pro pluribus)> [Oratio]{.oration}').replace('~O', '[Oratio]{.oration}')
        t = re.sub(r'%\(([^)]+)\)', r'[\1]{.mode}', t)
        t = re.sub(r'\{([^{}|]+)\|([^{}|]+)(?:\|([^{}|]*))?\}', s._link, t)
        t = re.sub(r'(?<![\]}\w])\{#([\w-]+)\}', lambda m: (s.reg(m[1]), f'[]{{#{m[1]}}}')[1], t)
        t = re.sub(r'\^(\[\]\{[^}]*\})?(\w)', r'[\2]{.lettrine}', t)
        t = re.sub(r'<(?!!--)', '[', t); t = re.sub(r'(?<!--)>', ']{.rubric}', t)
        t = re.sub(r'(?<![\w"=])=([^=\n]+)=(?![\w"=])', r'[\1]{.formula}', t)
        t = re.sub(r'\bV/', '℣.', t); t = re.sub(r'\bR/', '℟.', t)
        t = re.sub(r'(?<=[ \w])\+(?=[ ,.])|^\+(?= )', '✠', t)
        t = re.sub(r'(^|(?<=\s))\*(?=\s|$)', r'\\*', t, flags=re.M)
        return t
    def _page(s, m):
        s.page = int(m[1]); s.reg('pg-'+printed(s.page)); s.loc.setdefault(s.page, s.label)
        return page_comment(s.page)
    def _link(s, m):
        s.links.append((m[2], s.page, m[1]))
        c = f'<!-- orig. pag. {m[3]} -->' if m[3] else ''
        return f'[{m[1]}](@@{m[2]}@@){c}'
    def heading(s, lines):
        o = []; pre = ''
        for l in lines:
            m = re.match(r'(\{\{\d+\}\})?\s*(.*)', l)
            if m[1]: pre += s.inline(m[1])
            spans = []
            for part in m[2].split(' | '):
                mm = re.match(r'@([\w-]+) (.*?)(?: \{#([\w-]+)\})?$', part)
                if not mm: spans.append(s.inline(part)); continue
                cls, tx, i = mm.groups()
                if cls == 'titulus': s.tit = f't{roman(tx.split()[1])}'; s.prefix = s.tit; i = i or s.tit; s.label = 'Tit. '+tx.split()[1]
                elif cls == 'caput':
                    n = tx.split()[1]; n = '1' if n == 'UNICUM' else str(roman(n)) if re.fullmatch('[IVX]+', n) else n
                    s.prefix = f'{s.tit}-c{n}'; i = i or s.prefix; s.label = re.sub(r' cap\..*','',s.label)+f' cap. {n}'
                elif cls == 'item':
                    s.base = getattr(s,'base','x'); s.prefix = f'{s.base}-{tx.strip(".")}'; i = i or s.prefix
                elif cls == 'psalm' and not i:
                    k = re.search(r'\d+', tx)
                    if k: i = f'ps-{k[0]}-p{printed(s.page)}'
                    if i in s.ids: i += 'b'
                if s.page not in s.loc or s.loc[s.page] == '' or pre: s.loc[s.page] = s.label
                if i: s.reg(i)
                if cls in ('title', 'part', 'section', 'subtitle', 'hour'): s.heads.append([printed(s.page), i or s.prefix, tx])
                spans.append(f'[{s.inline(tx)}]{{.{cls}'+(f' #{i}' if i else '')+'}')
            o.append(' '.join(spans))
        s.add((pre+'\n\n' if pre else '')+'::: heading\n'+'\n\n'.join(o)+'\n:::')
    def target(s, text, page):
        """The text that an index entry refers to: the psalm of that number, or the
        heading on (or running over) that page whose words agree best with the entry."""
        m = re.match(r'(\d+) ', text)
        if m and s.file == '14-indices' and f'ps-{m[1]}-p{page}' in s.ids: return f'ps-{m[1]}-p{page}'
        stem = lambda x: {w[:5] for w in re.findall(r'[a-zæœ]{4,}', re.sub('[áéíóúýǽœ́]', lambda k: dict(zip('áéíóúýǽ', 'aeiouyæ')).get(k[0], k[0]), x.lower()))}
        c = [h for h in s.heads if h[0] == page] or [h for h in s.heads if h[0].isdigit() and int(h[0]) < int(page)][-1:]
        b = max(c, key=lambda h: len(stem(h[2]) & stem(text)))
        s.idxlog.append((text, page, b[1], b[2], len(stem(b[2]) & stem(text)), len(c)))
        return b[1]
    def index(s, ls):
        o = []
        for l in ls:
            m = re.match(r'(\{\{\d+\}\})?>> (.*?) \| (.*)$', l)
            pg = s.inline(m[1]) if m[1] else ''
            t, c = m[2], []
            for r in m[3].split():
                p, _, i = r.partition('='); i = i or s.target(t, p)
                s.links.append((i, s.page, t)); c.append((p, i))
            t = re.sub(r' ([Rr])$', r' [\1]{.reserved}', t)
            t = re.sub(r'^(\d+) ', r'[\1]{.num} ', s.inline(t))
            if s.short: o.append(f'- {pg}[{t}](@@{c[0][1]}@@)<!-- orig. pag. {c[0][0]} -->')
            else: o.append(f'- {pg}{t}: ' + '; '.join(f'[{s.idloc.get(i, "?")}](@@{i}@@)<!-- orig. pag. {p} -->' for p, i in c))
        s.add('\n'.join(o))
    def para(s, p):
        pg = ''
        m = re.match(r'((?:\{\{\d+\}\}\s*)+)(.*)', p, re.S)
        if m: pg = s.inline(m[1].strip()); p = m[2]
        m = re.match(r'(<?)((?:\{#[\w-]+\})?)(\d+) (?=\S)(.*)', p, re.S)
        if m and not p.startswith('!'):
            i = f'{s.prefix}-n{m[3]}'; s.reg(i)
            p = f'{m[1]}{m[2]}[{m[3]}]{{.num #{i}}} {m[4]}'
        p = re.sub(r'^(<?)([a-zA-Z]{1,4}|\d+)([.)])(?= )', lambda k: k[0] if k[3]=='.' and len(k[2])==1 and k[2].isupper() else k[1]+k[2]+'\\'+k[3], p)
        t = s.inline(p)
        s.add(pg + t.replace('\n', ' \\\n'))
    def run(s, src):
        src = re.sub(r'~(A|D|X|K|WW|W|OO|G)(?![A-Za-z])', lambda m: MACRO[m[1]], src)
        for b in re.split(r'\n[ \t]*\n', src):
            ls = [l.rstrip() for l in b.strip().split('\n') if l.strip()]
            while ls and re.match(r':(file|prefix|base|label|short)\b', ls[0]):
                k, v = ls.pop(0)[1:].split(' ', 1)
                if k == 'file': s.file = v; s.out.setdefault(v, [])
                elif k == 'label': s.label = v
                elif k == 'short': s.short = v == 'yes'
                elif k == 'base': s.base = v; s.prefix = v
                else: s.prefix = v
            if not ls: continue
            if ls[0] == '~E': ls[0] = '@exorcism Exorcismus | <(In plurali pro pluribus)>'
            if ls[0] == '---': s.add('* * *'); continue
            if re.match(r'(\{\{\d+\}\}\s*)?@', ls[0]): s.heading(ls); continue
            if re.match(r'(\{\{\d+\}\})?>> ', ls[0]): s.index(ls); continue
            if ls[0].startswith(':::'):
                s.add(ls[0]+'\n'+s.inline('\n'.join(ls[1:-1])).replace('\n', ' \\\n')+'\n'+ls[-1]); continue
            m = re.match(r'(\{\{\d+\}\}\s*)?!img (\S+)(?: (.*))?$', ls[0])
            if m:
                pg = s.inline(m[1].strip()) if m[1] else ''
                f = m[2]+'.jpg'
                if not os.path.exists(f'{ROOT}/text/images/{f}'): s.err.append('missing image '+f)
                s.add(f'{pg}![{m[3] or ""}](images/{f}){{.plate}}')
                if ls[1:]: s.para('\n'.join(ls[1:]))
                continue
            if re.match(r'(\{\{\d+\}\}\s*)?!m ', ls[0]):
                # chant: the staves (images), then the words sung
                o = []
                while ls and (m := re.match(r'(\{\{\d+\}\}\s*)?!m (\S+)$', ls[0])):
                    pg = s.inline(m[1].strip()) if m[1] else ''
                    f = f'chant/{s.page:04d}-{m[2]}.png'
                    s.staves.append((s.page, m[2]))
                    if not os.path.exists(f'{ROOT}/text/images/{f}'): s.err.append('missing image '+f)
                    o.append(f'{pg}![Cantus](images/{f}){{.staves}}'); ls.pop(0)
                if ls: o.append(s.inline('\n'.join(ls)).replace('\n', ' \\\n'))
                s.add('::: chant\n'+'\n\n'.join(o)+'\n:::')
                continue
            s.para('\n'.join(ls))
    def finish(s):
        for f, bl in s.out.items():
            t = '\n\n'.join(bl)+'\n'
            def r(m):
                i = m[1]
                if i not in s.ids: s.err.append(f'broken link #{i} in {f}'); return '#'+i
                return ('' if s.ids[i] == f else s.ids[i]+'.md')+'#'+i
            t = re.sub(r'@@([\w-]+)@@', r, t)
            t = re.sub(r'@LOC(\d+)@', lambda m: s.loc.get(int(m[1])+8, '?'), t)
            open(f'{ROOT}/text/{f}.md', 'w').write(t)
if __name__ == '__main__':
    a = A()
    # a source file that does not begin with an empty line continues the last paragraph
    a.run(''.join(open(f).read().rstrip('\n') for f in sorted(glob.glob(ROOT+'/work/src/*.txt'))))
    a.finish()
    if '-i' in sys.argv: print('\n'.join(' | '.join(map(str, x)) for x in a.idxlog))
    print('\n'.join(a.err)); print(len(a.ids), 'ids', len(a.links), 'links', len(a.err), 'problems')
