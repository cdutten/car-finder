#!/usr/bin/env python3
"""
AutoScout24 Car Scraper
Scrapes car listings based on CSV configuration and sends notifications
"""

import os
import csv
import json
import logging
import time
from datetime import datetime
from typing import List, Dict, Optional
from urllib.parse import urlencode

import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('scraper.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class AutoScout24Scraper:
    """Scraper for AutoScout24 car listings"""
    
    BASE_URL = "https://www.autoscout24.com"
    SEARCH_URL = f"{BASE_URL}/lst"
    
    def __init__(self, keywords: List[str] = None):
        """Initialize scraper with optional keywords to search for"""
        self.keywords = keywords or []
        self.max_pages = 3  # Default to 3 pages
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1'
        })
        # Disable SSL verification warnings
        import urllib3
        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
    
    def build_search_url(self, brand: str, model: str = None, price_min: int = None, 
                        price_max: int = None, fuel_type: str = None, doors_from: int = None,
                        doors_to: int = None, year_from: int = None, year_to: int = None,
                        mileage_to: int = None, gear: str = None, body_type: str = None,
                        condition: str = None, countries: str = None, **kwargs) -> str:
        """Build AutoScout24 search URL with filters"""
        
        # Start with brand and model in the path
        url_parts = [brand.lower().replace(' ', '-').replace('_', '-')]
        if model:
            url_parts.append(model.lower().replace(' ', '-').replace('_', '-'))
        
        path = '/'.join(url_parts)
        base_url = f"{self.SEARCH_URL}/{path}"
        
        # Build query parameters
        params = {}
        
        # Price filters
        if price_min:
            params['pricefrom'] = int(price_min)
        if price_max:
            params['priceto'] = int(price_max)
        
        # Fuel type mapping
        fuel_mapping = {
            'petrol': 'B',
            'diesel': 'D',
            'electric': 'E',
            'hybrid': 'H',
            'lpg': '2',
            'cng': '3'
        }
        if fuel_type and fuel_type.lower() in fuel_mapping:
            params['fuel'] = fuel_mapping[fuel_type.lower()]
        
        # Door filters
        if doors_from:
            params['doorfrom'] = int(doors_from)
        if doors_to:
            params['doorto'] = int(doors_to)
        
        # Year filters (first registration)
        if year_from:
            params['fregfrom'] = int(year_from)
        if year_to:
            params['fregto'] = int(year_to)
        
        # Mileage filter
        if mileage_to:
            params['kmto'] = int(mileage_to)
        
        # Gear type (transmission)
        gear_mapping = {
            'automatic': 'A',
            'manual': 'M',
            'semi-automatic': 'S'
        }
        if gear and gear.lower() in gear_mapping:
            params['gear'] = gear_mapping[gear.lower()]
        
        # Body type mapping
        body_mapping = {
            'sedan': '6',
            'saloon': '6',
            'suv': '5',
            'estate': '4',
            'wagon': '4',
            'coupe': '2',
            'convertible': '1',
            'van': '7',
            'small': '3'
        }
        if body_type and body_type.lower() in body_mapping:
            params['body'] = body_mapping[body_type.lower()]
            params['atype'] = 'C'  # Car type
        
        # Condition (Used/New)
        condition_mapping = {
            'new': 'N',
            'used': 'U',
            'both': 'N,U'
        }
        if condition and condition.lower() in condition_mapping:
            params['ustate'] = condition_mapping[condition.lower()]
        
        # Countries (semicolon-separated in CSV, comma-separated in URL)
        if countries:
            country_list = countries.replace(';', ',').upper()
            params['cy'] = country_list
        
        # Exclude damaged vehicles
        params['damaged_listing'] = 'exclude'
        
        # Upholstery: FL -> Full leather
        params['uph'] = 'FL'
        
        # Add sorting by newest first
        params['sort'] = 'age'
        params['desc'] = '1'
        
        if params:
            return f"{base_url}?{urlencode(params)}"
        return base_url
    
    def scrape_listing(self, url: str, max_pages: int = 3) -> List[Dict]:
        """Scrape car listings from a search URL (supports pagination)
        
        Args:
            url: Base search URL
            max_pages: Maximum number of pages to scrape (default: 3, ~60 cars)
        """
        all_cars = []
        
        for page in range(1, max_pages + 1):
            # Add page parameter to URL
            page_url = f"{url}&page={page}" if '?' in url else f"{url}?page={page}"
            logger.info(f"Scraping page {page}: {page_url}")
            
            try:
                response = self.session.get(page_url, timeout=30, verify=False)
                response.raise_for_status()
                
                soup = BeautifulSoup(response.content, 'lxml')
                
                # Find all car listing articles
                # AutoScout24 uses article tags with data-guid attribute
                listings = soup.find_all('article', {'data-guid': True})
                
                if not listings:
                    # Try alternative selectors
                    listings = soup.find_all('article', class_=lambda x: x and 'ListItem_article' in str(x))
                
                logger.info(f"Found {len(listings)} listings on page {page}")
                
                # If no listings found, we've reached the end
                if not listings:
                    logger.info(f"No more listings found, stopping at page {page}")
                    break
                
                for listing in listings:
                    try:
                        car_data = self._parse_listing(listing)
                        if car_data:
                            all_cars.append(car_data)
                    except Exception as e:
                        logger.warning(f"Error parsing listing: {e}")
                        continue
                
                # Be polite - wait between page requests
                if page < max_pages:
                    time.sleep(2)
                    
            except requests.RequestException as e:
                logger.error(f"Error fetching URL {page_url}: {e}")
                break
        
        logger.info(f"Total cars scraped: {len(all_cars)}")
        return all_cars
    
    def _parse_listing(self, listing) -> Optional[Dict]:
        """Parse individual car listing"""
        car = {}
        
        # Extract data from data attributes (more reliable)
        car['make'] = listing.get('data-make', '').upper()
        car['model'] = listing.get('data-model', '')
        
        # Extract title (make and model)
        title_elem = listing.find('h2')
        if title_elem:
            car['title'] = title_elem.get_text(strip=True)
        else:
            car['title'] = f"{car['make']} {car['model']}"
        
        # Extract price from data attribute
        data_price = listing.get('data-price')
        if data_price:
            car['price'] = int(data_price)
            car['price_formatted'] = f"€ {int(data_price):,}"
        
        # Extract year from data attribute or text
        first_reg = listing.get('data-first-registration')
        if first_reg:
            # Format is typically MM-YYYY or MM/YYYY
            year_parts = first_reg.replace('/', '-').split('-')
            if len(year_parts) >= 2:
                try:
                    car['year'] = int(year_parts[-1])
                except ValueError:
                    pass
        
        # Extract mileage from data attribute or text
        data_mileage = listing.get('data-mileage')
        if data_mileage:
            car['mileage'] = int(data_mileage)
            car['mileage_formatted'] = f"{int(data_mileage):,} km"
        
        # Extract location from text
        location_elem = listing.find('span', string=lambda x: x and any(country in str(x) for country in ['DE-', 'AT-', 'IT-', 'FR-', 'NL-', 'BE-', 'CH-']))
        if location_elem:
            car['location'] = location_elem.get_text(strip=True)
        
        # Extract URL - construct from GUID or find link
        guid = listing.get('data-guid')
        if guid:
            # Construct URL from GUID (AutoScout24 pattern)
            car['url'] = f"{self.BASE_URL}/offers/{guid}"
        else:
            # Fallback: try to find link with /offers/ in href
            link_elem = listing.find('a', href=lambda x: x and '/offers/' in x)
            if link_elem:
                href = link_elem['href']
                if href.startswith('/'):
                    href = self.BASE_URL + href
                car['url'] = href
        
        # Get full description for keyword search
        car['description'] = listing.get_text(' ', strip=True)
        
        # Check for keywords
        car['has_keywords'] = self._check_keywords(car.get('description', ''))
        
        return car if car.get('url') else None
    
    def _check_keywords(self, text: str) -> Dict[str, bool]:
        """Check if keywords are present in the text"""
        text_lower = text.lower()
        keyword_status = {}
        
        for keyword in self.keywords:
            keyword_status[keyword] = keyword.lower() in text_lower
        
        return keyword_status
    
    def scrape_from_config(self, config_file: str = 'search_config.csv') -> List[Dict]:
        """Scrape cars based on CSV configuration"""
        all_cars = []
        
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                
                for row in reader:
                    brand = row.get('brand', '').strip()
                    if not brand:
                        continue
                    
                    # Extract all filter parameters
                    model = row.get('model', '').strip() or None
                    price_min = row.get('price_min', '').strip() or None
                    price_max = row.get('price_max', '').strip() or None
                    fuel_type = row.get('fuel_type', '').strip() or None
                    doors_from = row.get('doors_from', '').strip() or None
                    doors_to = row.get('doors_to', '').strip() or None
                    year_from = row.get('year_from', '').strip() or None
                    year_to = row.get('year_to', '').strip() or None
                    mileage_to = row.get('mileage_to', '').strip() or None
                    gear = row.get('gear', '').strip() or None
                    body_type = row.get('body_type', '').strip() or None
                    condition = row.get('condition', '').strip() or None
                    countries = row.get('countries', '').strip() or None
                    
                    # Build search URL with all filters
                    search_url = self.build_search_url(
                        brand=brand,
                        model=model,
                        price_min=price_min,
                        price_max=price_max,
                        fuel_type=fuel_type,
                        doors_from=doors_from,
                        doors_to=doors_to,
                        year_from=year_from,
                        year_to=year_to,
                        mileage_to=mileage_to,
                        gear=gear,
                        body_type=body_type,
                        condition=condition,
                        countries=countries
                    )
                    
                    # Scrape listings (use configured max_pages)
                    cars = self.scrape_listing(search_url, max_pages=self.max_pages)
                    
                    # Add search criteria to each car
                    for car in cars:
                        car['search_brand'] = brand
                        car['search_model'] = model
                        car['search_criteria'] = {
                            'price_min': price_min,
                            'price_max': price_max,
                            'fuel_type': fuel_type,
                            'doors_from': doors_from,
                            'doors_to': doors_to,
                            'year_from': year_from,
                            'year_to': year_to,
                            'mileage_to': mileage_to,
                            'gear': gear,
                            'body_type': body_type,
                            'condition': condition,
                            'countries': countries
                        }
                    
                    all_cars.extend(cars)
                    
                    # Be polite - wait between requests
                    time.sleep(2)
        
        except FileNotFoundError:
            logger.error(f"Config file not found: {config_file}")
        except Exception as e:
            logger.error(f"Error reading config: {e}")
        
        return all_cars


def format_car_message(cars: List[Dict], keywords: List[str], telegram_safe: bool = False) -> str:
    """Format car listings as a human-readable message with emojis
    
    Args:
        cars: List of car dictionaries
        keywords: List of keywords to check
        telegram_safe: If True, format for Telegram (no Markdown bold)
    """
    
    if not cars:
        return "🚗 No cars found matching your criteria."
    
    if telegram_safe:
        # Telegram-safe format (no bold markdown)
        message = f"🚗 AutoScout24 Car Finder Report\n"
        message += f"📅 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        message += f"🔍 Found {len(cars)} car(s)\n"
        message += "=" * 50 + "\n\n"
        
        for idx, car in enumerate(cars, 1):
            title = car.get('title', 'Unknown Car')
            # Escape special characters for Telegram
            title = title.replace('_', ' ').replace('*', '').replace('[', '').replace(']', '')
            message += f"#{idx} {title}\n"
            
            # Basic info
            if car.get('price_formatted'):
                message += f"💰 Price: {car['price_formatted']}\n"
            
            if car.get('year'):
                message += f"📅 Year: {car['year']}\n"
            
            if car.get('mileage_formatted'):
                message += f"🛣️ Mileage: {car['mileage_formatted']}\n"
            
            if car.get('location'):
                loc = car['location'].replace('_', ' ').replace('*', '')
                message += f"📍 Location: {loc}\n"
            
            # Keyword status
            if keywords:
                message += f"✨ Features:\n"
                has_keywords = car.get('has_keywords', {})
                for keyword in keywords:
                    status = "✅" if has_keywords.get(keyword, False) else "❌"
                    message += f"  {status} {keyword}\n"
            
            if car.get('url'):
                message += f"🔗 {car['url']}\n"
            
            message += "\n" + "-" * 50 + "\n\n"
    else:
        # Console/email format with bold
        message = f"🚗 **AutoScout24 Car Finder Report**\n"
        message += f"📅 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        message += f"🔍 Found {len(cars)} car(s)\n"
        message += "=" * 50 + "\n\n"
        
        for idx, car in enumerate(cars, 1):
            message += f"**#{idx} {car.get('title', 'Unknown Car')}**\n"
            
            # Basic info
            if car.get('price_formatted'):
                message += f"💰 Price: {car['price_formatted']}\n"
            
            if car.get('year'):
                message += f"📅 Year: {car['year']}\n"
            
            if car.get('mileage_formatted'):
                message += f"🛣️ Mileage: {car['mileage_formatted']}\n"
            
            if car.get('location'):
                message += f"📍 Location: {car['location']}\n"
            
            # Keyword status
            if keywords:
                message += f"✨ Features:\n"
                has_keywords = car.get('has_keywords', {})
                for keyword in keywords:
                    status = "✅" if has_keywords.get(keyword, False) else "❌"
                    message += f"  {status} {keyword}\n"
            
            if car.get('url'):
                message += f"🔗 Link: {car['url']}\n"
            
            message += "\n" + "-" * 50 + "\n\n"
    
    return message


def save_results(cars: List[Dict], filename: str = None):
    """Save results to JSON file"""
    if filename is None:
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"results_{timestamp}.json"
    
    os.makedirs('results', exist_ok=True)
    filepath = os.path.join('results', filename)
    
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(cars, f, indent=2, ensure_ascii=False)
    
    logger.info(f"Results saved to {filepath}")
    return filepath


def main():
    """Main execution function"""
    logger.info("Starting AutoScout24 scraper")
    
    # Load keywords from environment
    keywords_str = os.getenv('SEARCH_KEYWORDS', 'Harman Kardon')
    keywords = [k.strip() for k in keywords_str.split(',') if k.strip()]
    
    # Load max pages setting
    max_pages = int(os.getenv('MAX_PAGES', '3'))
    
    logger.info(f"Searching for keywords: {keywords}")
    logger.info(f"Max pages per search: {max_pages}")
    
    # Initialize scraper
    scraper = AutoScout24Scraper(keywords=keywords)
    scraper.max_pages = max_pages
    
    # Scrape cars from config
    cars = scraper.scrape_from_config('search_config.csv')
    
    logger.info(f"Total cars found: {len(cars)}")
    
    # Save results
    if cars:
        save_results(cars)
        
        # Format message for console (with bold)
        message = format_car_message(cars, keywords, telegram_safe=False)
        print("\n" + message)
        
        # Send notification with Telegram-safe format
        try:
            from notifier import send_notification
            telegram_message = format_car_message(cars, keywords, telegram_safe=True)
            send_notification(telegram_message)
        except ImportError:
            logger.warning("Notifier module not found, skipping notification")
    else:
        logger.warning("No cars found")
    
    logger.info("Scraper finished")


if __name__ == "__main__":
    main()
