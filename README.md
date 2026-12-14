# Supplier catalogue automation

I used Selenium to collect product data from wholesale supplier portals. The catalogues were not all structured in the same way: some had barcodes in descriptions, some had carton prices behind a product variation, and some listed products that could not be sold in the intended territory.

This version uses three of those extraction patterns with fictional local pages. It keeps the product traversal, tab handling, barcode extraction, carton price calculation, eligibility checks and CSV output. The carton and territory CSVs use the numeric prices and fields expected by the catalogue normaliser in `ecommerce-procurement-analysis`. The description layout preserves the original price text; strip its currency symbols before normalisation.

```text
Catalogue pages -> product details -> barcode / price / case quantity -> CSV
                           -> availability and territory filters
```

## Run locally

Install Selenium (`python -m pip install -r requirements.txt`). Use an existing Firefox/geckodriver or Chrome/chromedriver installation. The driver path is explicit; the example does not need supplier access.

```sh
python demo.py --browser chrome --driver /path/to/chromedriver --output example_run
python -m unittest discover -s tests -v
```

The fictional inputs include a six-unit carton priced at £24 (unit price £4), an out-of-stock carton and a territory-restricted product. The output is separated by catalogue layout. A product with an empty price is retried and reported before the remaining products are collected. The territory catalogue discovers the last page and increments the page number, as the original adapter did (using local filenames instead of URL parameters). Four valid product rows are expected.

## About this version

The original portals, login sequences, supplier addresses and commercial data are not included. Some product-field selectors follow the original scripts and are exercised on fictional pages. The local page layouts, bounded retries and examples were prepared for publication. The extraction and calculation patterns are based on the original scripts; this is not a reproduction of any supplier's website. The unit tests verify parsing and local-path checks. The examples were independently checked with headless Chrome 158, ChromeDriver 158 and Selenium 4.55.0 on Linux with Python 3.13.18. Firefox and Windows have not been verified.

## Known limitations

The original parsing assumes simple carton labels and UK-style prices without thousands separators. The description case regex can also match an incidental `x` followed by a number. The example is not a general-purpose catalogue parser.
