import argparse
import csv
from pathlib import Path
from catalogue import collect
from local_browser import FIXTURES, open_browser

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--browser', choices=['firefox', 'chrome'], default='firefox')
    parser.add_argument('--driver', required=True, help='Path to an installed WebDriver executable')
    parser.add_argument('--output', type=Path, default=Path('example_run'))
    args = parser.parse_args()
    driver = open_browser(args.browser, args.driver)
    try:
        args.output.mkdir(parents=True, exist_ok=False)
        for mode in ('description', 'carton', 'territory'):
            failures = collect(driver, mode, (FIXTURES / mode / 'page1.html').as_uri(), args.output / f'{mode}.csv')
            expected_failures = [('no-price.html', 'IndexError')] if mode == 'carton' else []
            assert failures == expected_failures, (mode, failures)
            if failures:
                print(f'{mode}: skipped malformed product after three attempts: {failures[0][0]}')
    finally:
        driver.quit()
    expected = {'description': 2, 'carton': 1, 'territory': 1}
    for mode, count in expected.items():
        with (args.output / f'{mode}.csv').open(encoding='utf-8', newline='') as f:
            rows = list(csv.DictReader(f))
        assert len(rows) == count, (mode, rows)
        if mode == 'carton':
            assert float(rows[0]['PRICE']) == 4.0
            assert float(rows[0]['CASE QUANTITY']) == 6.0
        if mode == 'territory':
            assert rows[0]['TITLE'] == 'DEMO-01'
    print(f'Catalogue outputs: {args.output}; 4 product rows verified')
