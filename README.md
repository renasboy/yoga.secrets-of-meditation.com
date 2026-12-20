# yoga.secrets-of-meditation.com
Yoga - Secrets of Meditation - AI generated.

# Patanjali’s Yoga Sutras

This is a self-contained HTML reader for yoga.secrets-of-meditation.com. The files inside `dist/` are ready to upload.

## Hosting

1. Put the **contents** of `dist/` in the document root of the new subdomain. For the ready-to-host ZIP, extract the archive directly there. Its first level contains `index.html`, `assets/`, `it/`, `nl/`, `pt/` and the PDFs.
2. Point the subdomain at the static hosting provider and enable HTTPS. The included CNAME is for GitHub Pages. Other hosts can ignore it. Keep the main Secrets of Meditation site in its existing location.
3. Check `/#01.01`, `/nl/#03.21`, `/it/#04.34` and `/pt/#02.01` on the new host. The site uses ordinary directory indexes and hash links. It needs no server routes, package install, API keys or translation service.

For local reading, open `dist/index.html` in a browser. File URLs can restrict clipboard and saved reading position. HTTPS provides the most consistent experience.

## Using the reader

- Open a book or search by number, Sutra wording or commentary. A search for `2.3` goes to `02.03`. The slash key opens search. Left and right cursor keys move between Sutras.
- Use Aa to change size and line spacing, start continuous reading or enter silence mode. Escape exits silence mode.
- Changing language preserves the active Sutra. The last paragraph and display settings are stored in the same browser when available. The read-aloud control appears in single-Sutra mode if the browser reports an installed local voice for the selected language.
- The chapter credit opens the matching page in the PDF when the viewer supports page links.

## Text and attribution

The English reader uses the supplied 195-file condensed edition. Its numbering follows the four books of 51, 55, 55 and 34 Sutras. The English PDF is the existing 51-page edition and retains its own original numbering. Reader 03.21 and 04.34 each combine two passages from that PDF. Reader 04.27 and 04.28 divide a passage. The page links account for these differences.

Italian, Dutch and Portuguese are AI translations from the condensed English edition and have not received a specialist language review. The localized PDFs use the reader numbering. Sanskrit transliterations are retained as supplied.

The design, meditation figure, signature, icons and color schemes are adapted from [Secrets of Meditation by Ego Programus](https://github.com/renasboy/secrets-of-meditation.com). The Yoga Sutras title artwork is new. The PDFs use Lora and Lato. Font licenses are included with the source files.

## Editing the source

Edit the Markdown in `src/editions/`, the interface in `src/labels.txt`, and translated chapter names in `src/chapters.txt`. The English chapter credits provide the volume and chapter mapping. The layout is in `src/page.html` and styling and interactions are in `dist/assets/book.css` and `dist/assets/book.js`.

Run `python3 build.py` from the source directory to refresh the four HTML files with Python 3.10 or later. Keep the assets and PDFs already in `dist/`. The builder only rewrites HTML and host metadata.

After translation edits, regenerate the PDF files with `python3 pdfs.py` before rebuilding. This optional step needs ReportLab. The English PDF is a separate original and must be updated separately if the English text changes. Run `python3 verify.py` with lxml and PyMuPDF installed to check all the numbered entries, links and PDF pages. Use `node --check dist/assets/book.js` to check the script syntax.
