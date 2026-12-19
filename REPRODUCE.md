# Reproduce

Python 3 with Pillow (with WOFF2 support in its FreeType) and NumPy. From this folder:

    python3 -I build/lines.py     # finds the printed lines of the signed pages, lays the typed text on them: record/lines.tsv
    python3 -I build/build.py     # draws cards/*.png and *.html, writes elements.tsv, crops.tsv, quotations.tsv, layout.tsv
    python3 -I build/views.py     # optional: 1200, 430 and 390 px views and a contact sheet
    python3 -I record/after_the_veto/check_override.py record/after_the_veto/OVERRIDE.tsv   # finds every quotation of OVERRIDE.tsv again in its saved page; a planted false one must be NOT FOUND (record/after_the_veto/CHECK_OUTPUT.txt)
    sha256sum -c MANIFEST.sha256

`build.py` stops if a quotation is not in the typed text letter for letter, a mark leaves its crop, a string is under 70 px or a card is over 3750 px high. Colours and type sizes stand in one table at its top. The page images were made from the PDF at 200 dots per inch (`pdftoppm -r 200 -png`). Another Pillow or FreeType version can change the picture's bytes without changing its words.

`lines.py` uses the fixed letter pitch of the typed pages: the ink width of a line gives its number of letters. All 173 typed lines agree with the typed text to within one letter.

The fact sheet block of card 2: build/build.py crops `record/page_images/fact_sheet_page_3300.png` (the saved fact sheet page as a browser drew it, 3300 px wide) to the box FS_BOX and tints the ink boxes FS_MARKS; the sentence it marks is checked letter for letter in `record/whitehouse_fact_sheet_epstein_victims_bill_of_rights.txt` (the build stops if it is not found once).
