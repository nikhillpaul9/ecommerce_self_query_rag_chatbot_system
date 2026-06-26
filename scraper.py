import csv
import json
import time
import random
import re
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

class AmazonTVScraper:
    def __init__(self, csv_filepath: str, output_filepath: str):
        self.csv_filepath = csv_filepath
        self.output_filepath = output_filepath
        self.driver = self._init_driver()

    def _init_driver(self):
        """Initializes a stealthy Selenium Chrome driver."""
        options = Options()
        # We run this WITHOUT headless mode by default. 
        # Amazon often blocks headless browsers. If a CAPTCHA appears, you can manually solve it in the window.
        options.add_argument('--headless') 
        
        options.add_argument('--disable-gpu')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument("--window-size=1920,1080")
        
        # Stealth settings to bypass basic bot detection
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option('useAutomationExtension', False)
        
        # Realistic User Agent
        options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
        
        driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
        
        # Further mask webdriver presence
        driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        return driver

    def _extract_number(self, text: str) -> float:
        if not text: return None
        match = re.search(r'(\d+(?:\.\d+)?)', text.replace(',', ''))
        return float(match.group(1)) if match else None

    def _get_product_id(self, url: str) -> str:
        match = re.search(r'/dp/([A-Z0-9]{10})', url)
        return match.group(1) if match else "UNKNOWN_ID"

    def parse_product_page(self, html_content: str, url: str, preset_brand: str) -> dict:
        """Extracts all required TV details from the rendered HTML DOM."""
        soup = BeautifulSoup(html_content, "html.parser")
        
        # 1. Base details
        title_el = soup.select_one("#productTitle")
        title = title_el.get_text().strip() if title_el else "Unknown Title"
        
        rating_el = soup.select_one("span.a-icon-alt")
        rating = self._extract_number(rating_el.get_text()) if rating_el else 0.0

        # 2. Pricing block (MRP & Selling Price)
        mrp_price = None
        selling_price = 0.0
        
        mrp_el = soup.select_one('.a-text-price span.a-offscreen')
        if mrp_el: 
            mrp_price = self._extract_number(mrp_el.get_text())
            
        sell_el = soup.select_one('span.a-price-whole')
        if sell_el: 
            selling_price = self._extract_number(sell_el.get_text())

        # 3. Coupons
        coupon_text = None
        coupon_el = soup.select_one('#couponText, label[id^="coupon-"] span.a-color-success, span.promoPriceBlockMessage')
        if coupon_el: 
            coupon_text = coupon_el.get_text().strip()

        # 4. Image URL extraction
        image_url = None
        image_el = soup.select_one('#landingImage, #imgTagWrapperId img')
        if image_el:
            image_url = image_el.get('data-old-hires') or image_el.get('src')

        # 5. Specifications & Features
        specs = {
            "brand": preset_brand,
            "screen_size_inches": None,
            "resolution_type": None,
            "display_technology": None,
            "refresh_rate_hz": None
        }
        
        special_features = []

        # Parse overview table rows for tech specs (This handles Amazon's modern layout)
        spec_rows = soup.select('tr.a-spacing-small, table.a-normal tr')
        for row in spec_rows:
            label_el = row.select_one('td.a-span3 span, span.a-text-bold')
            val_el = row.select_one('td.a-span9 span, span.po-break-word')
            
            if label_el and val_el:
                label = label_el.get_text().strip().lower()
                val = val_el.get_text().strip()
                
                if 'screen size' in label:
                    specs['screen_size_inches'] = self._extract_number(val)
                elif 'resolution' in label:
                    specs['resolution_type'] = val
                elif 'display technology' in label or 'panel' in label:
                    specs['display_technology'] = val
                elif 'refresh rate' in label:
                    specs['refresh_rate_hz'] = self._extract_number(val)
                elif 'special feature' in label:
                    special_features = [f.strip() for f in val.split(',')]

        # Fallback for special features if the overview table lacked them
        if not special_features:
            features_el = soup.select('#feature-bullets ul li span.a-list-item')
            special_features = [f.get_text().strip() for f in features_el if f.get_text().strip()]

        return {
            "_id": self._get_product_id(url),
            "title": title,
            "url": url,
            "image_url": image_url,
            "mrp_price_inr": mrp_price,
            "selling_price_inr": selling_price,
            "coupon_discount": coupon_text,
            "rating": rating,
            "specifications": specs,
            "special_features": special_features
        }

    def run_scraper(self):
        results = []
        
        try:
            with open(self.csv_filepath, mode='r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                rows = list(reader)
        except FileNotFoundError:
            print(f"Error: Could not find the file '{self.csv_filepath}'.")
            return

        print(f"Starting Selenium scrape for {len(rows)} products...")
        
        for idx, row in enumerate(rows):
            brand = row.get("Brand", "Unknown")
            url = row.get("Link")
            if not url: continue
            
            print(f"[{idx+1}/{len(rows)}] Loading: {url}")
            try:
                self.driver.get(url)
                
                # Wait for the product title to load, or timeout after 10 seconds
                try:
                    WebDriverWait(self.driver, 10).until(
                        EC.presence_of_element_located((By.ID, "productTitle"))
                    )
                except Exception:
                    print("   -> Page took too long to load or CAPTCHA detected. Attempting to parse anyway...")
                
                # Scroll down slightly to trigger lazy-loaded elements (like specs)
                self.driver.execute_script("window.scrollBy(0, 700);")
                time.sleep(2) # Give JS a moment to render after scrolling
                
                html_content = self.driver.page_source
                parsed_data = self.parse_product_page(html_content, url, brand)
                
                if parsed_data["title"] == "Unknown Title":
                    print("   -> Warning: Could not find product title. Check if Amazon is demanding a CAPTCHA in the browser window.")
                else:
                    results.append(parsed_data)
                    print(f"   -> Success: {parsed_data['title'][:50]}... | {parsed_data['selling_price_inr']} INR")
                
            except Exception as e:
                print(f"   -> Error processing {url}: {e}")
                
            # Random delay between 3 and 7 seconds to mimic human browsing
            time.sleep(random.uniform(3, 7))

        with open(self.output_filepath, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=4, ensure_ascii=False)
            
        print(f"\nScraping complete. Saved {len(results)} records to {self.output_filepath}")

    def __del__(self):
        """Clean up the browser when done."""
        try:
            if hasattr(self, 'driver'):
                self.driver.quit()
        except Exception:
            pass

if __name__ == "__main__":
    # Ensure you run pip install selenium webdriver-manager beautifulsoup4
    scraper = AmazonTVScraper(
        csv_filepath="amazon_product_links.csv", 
        output_filepath="scraped_tvs.json"
    )
    scraper.run_scraper()