# Notation of `work/src/*.txt`

One file per batch of pages, named after its first PDF page. `tools/assemble.py` joins them in order. A file that begins with an empty line starts a new paragraph; otherwise it continues the last one.

```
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
  !img name alt       illustration images/name.jpg
  newline in a paragraph = line break
  :label X :base X :short yes|no   how a place is named in the index (label, id base, style)
  @item N {#id}       numbered blessing; without an id it gets PREFIX-N
  @psalm Psalmus 50   gets the id ps-50-pNN (NN = printed page)
  12 text             paragraph number at the start of a paragraph (also <12 text>)
  >> entry | 98 177   index entry; pages are resolved to the headings on them
     | 68=some-id     ... or to the id given.   `assemble.py -i` lists the matches
  ^[text]             footnote        *text*  italic        ::: center|right|vernacula  block
  <!-- sic: ... -->   misprint kept as printed
```

Macros: see `MACRO` in `tools/assemble.py`.
