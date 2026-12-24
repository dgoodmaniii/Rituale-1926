# Rituale Romanum (Pustet, 1925)

A transcription of the *Rituale Romanum*, "editio prima juxta typicam", Ratisbon, Friedrich Pustet, 1925 (the title page is dated 1925), with its Appendix, indices and the Supplement for the United States. It was read by eye from the page images of `rit-01.pdf` and `rit-02.pdf`, all 646 pages. The OCR layer was not used as a source; afterwards it served only to flag places to look at again, and each was judged from the page.

## Contents

| File | Contents | Printed pages |
|---|---|---|
| `text/00-praefatio.md` | Title, approbations, decree, Apostolic Constitution | front matter |
| `text/01-titulus-i.md` … `12-titulus-xii.md` | Tituli I–XII | 1–364 |
| `text/13-appendix.md` | Appendix: baptism, blessings not reserved, reserved, proper to orders and places | 365–592 |
| `text/14-indices.md` | Indices | 593–610 |
| `text/15-supplementum.md` | Supplement for the American provinces | (1)–(28) |
| `text/images/` | Plates, headpieces, arms; `chant/` holds the staves | |
| `text/rituale.css` | Optional stylesheet | |
| `latex/` | The LaTeX edition; `chant/` holds the notes in gabc | |
| `tools/` | The scripts that made the images and the LaTeX | |

To make one HTML page (run it inside `text/`):

    pandoc -s -c rituale.css --metadata title="Rituale Romanum" -M lang=la [01]*.md -o rituale.html

Links between files are written `12-titulus-xii.md#t12-c6`. For a single page, strip the file name first, since ids are unique across the whole book:

    sed -E 's/\]\([0-9]{2}-[a-z-]+\.md#/](#/g' [01]*.md | pandoc -s -c rituale.css --metadata title="Rituale Romanum" -M lang=la -o rituale.html

## Markup

Pandoc Markdown. No Markdown headings are used; headings are semantic spans in a `::: heading` block.

* Headings: `part`, `titulus`, `caput`, `title`, `subtitle`, `section`, `item`, `blessing`, `exorcism`, `oration`, `unction`, `psalm`, `canticle`, `hymn`, `lesson`, `hour`, `nocturn`, `occasion`, `citation`, `approval`.
* Text: `rubric` (printed in red), `formula` (sacred words quoted within an instruction), `lettrine`, `num` (paragraph number), `antiphon`, `responsory`, `mode`, `reserved` (the R of the indices).
* Blocks: `chant`, `vernacula` (vernacular formulas printed at the foot of the page), `center`, `right`.
* ✠ marks the printed cross; ℣ ℟, `*` and † are as printed.

## Editorial policy

* æ and œ are always ligatures, and consonantal i is always j, whatever the original prints. Proper names such as Israel, Michael and Noe are left alone.
* Spelling, punctuation and accents otherwise follow the print. Words broken at the end of a line are joined.
* Cross-references by page ("pag. 367", "ut supra") are links to the text meant. The page number the book prints is kept in a comment beside the link.
* The indices give, for each entry, its place in the book (Titulus, chapter, number) in place of a page number.
* Page numbers appear only in comments, `<!-- pdf 213 (rit-01.pdf p. 213) = p. 205 -->`, each with an anchor `#pg-205` (`#pg-s-5` in the Supplement).
* Running heads, signatures and catchwords are omitted. So are a former owner's pencil marks.
* Expanded: responses abbreviated in the litanies ("mis.", "líb."), responses printed once beside a brace, and ditto marks in the indices.
* Colour is recorded only as `rubric`; stray red punctuation or numerals inside black text are not marked.
* Chant is given as an image of the staves, followed by its words as text. The notes themselves are encoded in `latex/chant/`.

## Misprints kept as printed

Each has a `<!-- sic … -->` comment in the text.

| Page | Printed | For |
|---|---|---|
| 21 | deces | decet |
| 51 | tu idóneus | ut idóneus |
| 79 | tamem | tamen |
| 264 | abhibitis | adhibitis |
| 298 | reverentur | reverenter |
| 325 | Jeus | Jesu |
| 440 | ob ómnibus | ab ómnibus |
| 450 | sánginis | sánguinis |
| 596 | in casa | in casu |
| 607, 609 | references 623, 518 | 409, 517 |

Also noticed: "ræparáta" for præparáta (p. 484), where the missing p has been restored; the plate facing Titulus V cites Luc. 23, 42 (its text is Luc. 22, 42); and two wrong page references, 166 for 162 (p. 148) and 856 for 556 (p. 558), whose links go to the right place.

## How it is built

The readings are in `work/src/`, in a compact notation described in `work/CONVENTIONS.md`. `python3 tools/assemble.py` writes `text/*.md` from them and reports broken links, duplicate ids and missing images. Make corrections in `work/src/`, then run it again. `tools/staves.py` and `tools/plates.py` cut the images from 300 dpi page images.

## LaTeX edition

`latex/rituale.tex` is the whole book as one document for LuaLaTeX. It is made from `text/` by `tools/to_latex.py`; do not edit it by hand. The design is in `latex/rituale-preamble.tex` and follows the LaTeX edition of the *Breviarium Romano-Seraphicum*.

    ./build.sh             # 6 x 9 inches, for printing on demand: build/rituale-6x9.pdf
    ./build.sh pocket      # 110 x 180 mm, like the original: build/rituale.pdf
    ./build.sh --docker    # with TeX Live in a container

The script turns the chant into `.gtex` files with `gregorio` and runs LuaLaTeX three times; `./build.sh --help` lists its options. `latex/rituale-6x9.tex` only chooses the page size.

It needs TeX Live 2025 or later with Gregorio and GregorioTeX, and the font Symbola, which is not in TeX Live (Debian/Ubuntu: `fonts-symbola`).

* The page is small, in one column, with a red frame and a running title, like the original's. Psalms and litanies are in two columns.
* Page numbers in references and in the indices are those of the new edition (`\pageref`). The original's page numbers stand only in comments in the source.
* Headings printed in capitals are set in capitals and lower case.
* The red is a spot colour, PANTONE 1805 C; in the 6 x 9 format it is plain CMYK.
* The PDF is tagged (PDF 2.0, PDF/UA-2) and has bookmarks.
* The half title and title page are those of the new edition (`latex/title-pages.tex`, brought in by `latex/rituale-front.tex` with the notice on the verso). The front matter has Roman page numbers; page 1 is Titulus I.
* Left out: the original's title page with its blank leaves, and the last leaf.

### Chant

`latex/chant/*.gabc` holds the 128 chants of the book, one file each, named after the page of the PDF and the staves on which the chant begins (`0160-1-8.gabc`: page 160, staves 1 to 8). They were read from the 514 printed staves with the help of a program, engraved again, and compared with the original staff by staff.

* Clefs, flats, bars, quilismata, liquescent notes and the grouping of the notes follow the print. Line ends do not; the custos is set by GregorioTeX.
* The words have the spelling of the transcription (j, æ, œ).
* The mode and the kind of piece, printed at the left of the first staff, stand over the initial.
* Where the print sets several verses under one staff (the litany, p. 462), each verse has its notes written out.
