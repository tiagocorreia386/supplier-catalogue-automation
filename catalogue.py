"""Three original product-extraction patterns, exercised on fictional local pages."""
import csv
import re
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import url2pathname
from local_browser import FIXTURES, local_url


def description_fields(description, name, price):
    # Barcode from the description; case quantity from the title.
    pattern = r'\b\d{7,}\b'
    try:
        ean = re.search(pattern, description, re.IGNORECASE).group()
    except AttributeError:
        ean = "Not Available"
    try:
        units = re.search(r'x\s*(\d+)', name).group(1)
    except AttributeError:
        units = 1
    return {'PRICE': price, 'EAN': ean, 'CASE QUANTITY': units, 'TITLE': name}


def carton_fields(title, ean, units_text, price_text):
    units = float(re.sub(r'\D', '', units_text))
    price_case = float(price_text.split()[0].replace("£", ""))
    price = float(price_case / units)
    return {'PRICE': price, 'EAN': ean, 'TITLE': title, 'CASE QUANTITY': units}


def territory_fields(ean, code, price_aux, restricted):
    if restricted:
        return None
    price = float(re.sub(r'[^0-9.]', '', price_aux))
    return {'PRICE': price, 'EAN': ean, 'TITLE': code, 'CASE QUANTITY': 1}


def read_product(driver, mode):
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support.ui import WebDriverWait, Select
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.common.exceptions import NoSuchElementException, TimeoutException
    wait = WebDriverWait(driver, 5)
    if mode == 'description':
        description_element = wait.until(EC.visibility_of_element_located((By.XPATH, "//span[@itemprop='description']")))
        description = description_element.text
        name = driver.find_element(By.CSS_SELECTOR, "h1 [itemprop='name']").text
        price = driver.find_element(By.CSS_SELECTOR, "[itemprop='price']").text
        return description_fields(description, name, price)
    if mode == 'carton':
        title = wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, '.product-title'))).text
        try:
            driver.find_element(By.ID, 'additional-information').click()
        except NoSuchElementException:
            pass
        try:
            barcode_element = driver.find_element(By.XPATH, "//th[contains(translate(text(), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'code')]/following-sibling::td/p")
            ean = barcode_element.text.strip()
        except NoSuchElementException:
            ean = 'N/A'
        dropdown = driver.find_element(By.ID, 'product-type')
        select = Select(dropdown)
        select.select_by_value('carton-pack')
        units_text = wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, '.variation-description p'))).text
        price_text = driver.find_element(By.CSS_SELECTOR, '.variation-price').text
        out_of_stock = any(el.is_displayed() for el in driver.find_elements(By.CSS_SELECTOR, '.out-of-stock'))
        if out_of_stock or ean == 'N/A':
            return None
        return carton_fields(title, ean, units_text, price_text)
    if mode == 'territory':
        # Original eligibility check precedes barcode, item code and price extraction.
        restricted = any(el.is_displayed() for el in driver.find_elements(By.CSS_SELECTOR, '.territory-restricted'))
        if restricted:
            return None
        ean = driver.find_element(By.XPATH, "//p[contains(text(), 'GTIN/EAN:')]/following-sibling::p").text.strip()
        code = driver.find_element(By.XPATH, "//p[contains(text(), 'Item code:')]/following-sibling::p").text.strip()
        price_aux = driver.find_element(By.CLASS_NAME, 'total-price').text
        return territory_fields(ean, code, price_aux, restricted)
    raise ValueError('Unknown catalogue layout')


def save_to_csv(row, csv_file_path):
    # Original append pattern and catalogue field names.
    file_exists = Path(csv_file_path).exists()
    with open(csv_file_path, 'a', newline='', encoding='utf-8') as csvfile:
        fieldnames = ['PRICE', 'EAN', 'TITLE', 'CASE QUANTITY']
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        if not file_exists or Path(csv_file_path).stat().st_size == 0:
            writer.writeheader()
        writer.writerow(row)


def numbered_pages(start, last):
    # The original territory catalogue discovered its last page, then incremented the page number.
    # Local fixture filenames replace the original URL query parameter.
    start_path = Path(url2pathname(urlsplit(local_url(start)).path))
    last_path = Path(url2pathname(urlsplit(local_url(last)).path))
    first = re.fullmatch(r'page(\d+)\.html', start_path.name)
    final = re.fullmatch(r'page(\d+)\.html', last_path.name)
    if not first or not final or start_path.parent != last_path.parent:
        raise ValueError('Invalid numbered catalogue pages')
    first_page, last_page = int(first.group(1)), int(final.group(1))
    if not 1 <= first_page <= last_page <= 1000:
        raise ValueError('Invalid catalogue page range')
    return [local_url((start_path.parent / f'page{n}.html').as_uri())
            for n in range(first_page, last_page + 1)]


def collect(driver, mode, start, output):
    from selenium.webdriver.common.by import By
    # Original catalogue loop, product tabs and per-product recovery; bounded for fixtures.
    current_url = local_url(start)
    numbered = None
    if mode == 'territory':
        driver.get(current_url)
        last = driver.find_elements(By.CSS_SELECTOR, 'a.last-page')
        if last:
            numbered = iter(numbered_pages(current_url, last[0].get_attribute('href')))
            current_url = next(numbered)
    seen = set()
    failures = []
    while current_url not in seen:
        seen.add(current_url)
        driver.get(current_url)
        catalogue_tab = driver.current_window_handle
        href_list = [local_url(el.get_attribute('href')) for el in driver.find_elements(By.CSS_SELECTOR, 'a.product-link')]
        pages = driver.find_elements(By.CSS_SELECTOR, 'a.next-page')
        if numbered is not None:
            next_url = next(numbered, None)
        else:
            next_url = local_url(pages[0].get_attribute('href')) if pages else None
        for link in href_list:
            for attempt in range(1, 4):
                try:
                    driver.switch_to.new_window('tab')
                    driver.get(link)
                    row = read_product(driver, mode)
                except Exception as exc:
                    # Isolate a malformed product, as the original adapters did.
                    if attempt == 3:
                        failures.append((Path(link).name, type(exc).__name__))
                else:
                    if row is not None:
                        save_to_csv(row, output)
                    break
                finally:
                    for handle in driver.window_handles:
                        if handle != catalogue_tab:
                            driver.switch_to.window(handle)
                            driver.close()
                    driver.switch_to.window(catalogue_tab)
        if next_url is None:
            break
        current_url = next_url
    return failures
