import unittest
from catalogue import description_fields, carton_fields, territory_fields, numbered_pages
from local_browser import local_url, FIXTURES

class CatalogueTests(unittest.TestCase):
    def test_description_barcode_and_case(self):
        row = description_fields('Barcode 0012345678905', 'Puzzle x 6', '£3.50')
        self.assertEqual((row['EAN'], row['CASE QUANTITY']), ('0012345678905', '6'))

    def test_single_unit_and_missing_barcode(self):
        row = description_fields('No code', 'Puzzle', '£3.50')
        self.assertEqual((row['EAN'], row['CASE QUANTITY']), ('Not Available', 1))

    def test_carton_price(self):
        row = carton_fields('Puzzle', '0012345678919', '6 units', '£24.00')
        self.assertEqual((row['PRICE'], row['CASE QUANTITY']), (4.0, 6.0))

    def test_territory_exclusion(self):
        self.assertIsNone(territory_fields('', '', '', True))
        self.assertEqual(territory_fields('0012345678936', 'DEMO-01', '£5.25', False)['PRICE'], 5.25)

    def test_numbered_pages(self):
        first = (FIXTURES / 'territory/page1.html').as_uri()
        last = (FIXTURES / 'territory/page2.html').as_uri()
        self.assertEqual(numbered_pages(first, last), [first, last])
        with self.assertRaises(ValueError):
            numbered_pages(last, first)
        with self.assertRaises(ValueError):
            numbered_pages(first, (FIXTURES / 'carton/page2.html').as_uri())

    def test_local_only(self):
        self.assertEqual(local_url((FIXTURES / 'carton/page1.html').as_uri()), (FIXTURES / 'carton/page1.html').as_uri())
        with self.assertRaises(ValueError):
            local_url('https://example.invalid')
        with self.assertRaises(ValueError):
            local_url((FIXTURES.parent / 'README.md').as_uri())
