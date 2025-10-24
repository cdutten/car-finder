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
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1'
        })
    
    def build_search_url(self, brand: str, model: str = None, price_min: int = None, 
                        price_max: int = None, fuel_type: str = None, doors: int = None) -> str:
        """Build AutoScout24 search URL with filters"""
        
        # Start with brand and model in the path
        url_parts = [brand.lower().replace(' ', '-').replace('_', '-')]
        if model:
            url_parts.append(model.lower().replace(' ', '-').replace('_', '-'))
        
        path = '/'.join(url_parts)
        base_url = f"{self.SEARCH_URL}/{path}"
        
        # Build query parameters
        params = {}
        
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
        
        if doors:
            params['doors'] = int(doors)
        
        # Add sorting by newest first
        params['sort'] = 'age'
        params['desc'] = '1'
        
        if params:
            return f"{base_url}?{urlencode(params)}"
        return base_url
    
    def scrape_listing(self, url: str) -> List[Dict]:
        """Scrape car listings from a search URL"""
        logger.info(f"Scraping: {url}")
        
        try:
            response = self.session.get(url, timeout=30)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'lxml')
            cars = []
            
            # Find all car listing articles
            # AutoScout24 uses article tags with data-item-name attribute
            listings = soup.find_all('article', {'data-item-name': True})
            
            if not listings:
                # Try alternative selectors
                listings = soup.find_all('div', class_=lambda x: x and 'ListItem_article' in x)
            
            logger.info(f"Found {len(listings)} listings")
            
            for listing in listings:
                try:
                    car_data = self._parse_listing(listing)
                    if car_data:
                        cars.append(car_data)
                except Exception as e:
                    logger.warning(f"Error parsing listing: {e}")
                    continue
            
            return cars
            
        except requests.RequestException as e:
            logger.error(f"Error fetching URL {url}: {e}")
            return []
    
    def _parse_listing(self, listing) -> Optional[Dict]:
        """Parse individual car listing"""
        car = {}
        
        # Extract title (make and model)
        title_elem = listing.find('h2') or listing.find('span', class_=lambda x: x and 'title' in str(x).lower())
        if title_elem:
            title = title_elem.get_text(strip=True)
            car['title'] = title
            # Try to split into make and model
            parts = title.split(' ', 1)
            car['make'] = parts[0] if parts else ''
            car['model'] = parts[1] if len(parts) > 1 else ''
        
        # Extract price
        price_elem = listing.find('span', class_=lambda x: x and 'price' in str(x).lower())
        if not price_elem:
            price_elem = listing.find('p', class_=lambda x: x and 'price' in str(x).lower())
        if price_elem:
            price_text = price_elem.get_text(strip=True)
            # Extract numbers from price
            price_clean = ''.join(filter(lambda x: x.isdigit(), price_text))
            car['price'] = int(price_clean) if price_clean else None
            car['price_formatted'] = price_text
        
        # Extract year
        year_elem = listing.find('span', string=lambda x: x and any(str(y) in str(x) for y in range(1990, 2030)))
        if year_elem:
            year_text = year_elem.get_text(strip=True)
            year_match = ''.join(filter(str.isdigit, year_text))[:4]
            car['year'] = int(year_match) if year_match and len(year_match) == 4 else None
        
        # Extract mileage
        mileage_elem = listing.find('span', string=lambda x: x and 'km' in str(x).lower())
        if mileage_elem:
            mileage_text = mileage_elem.get_text(strip=True)
            mileage_clean = ''.join(filter(lambda x: x.isdigit(), mileage_text))
            car['mileage'] = int(mileage_clean) if mileage_clean else None
            car['mileage_formatted'] = mileage_text
        
        # Extract location
        location_elem = listing.find('span', class_=lambda x: x and 'location' in str(x).lower())
        if not location_elem:
            # Try finding by icon or other indicators
            location_elem = listing.find('span', string=lambda x: x and any(country in str(x) for country in ['DE', 'AT', 'IT', 'FR', 'NL', 'BE']))
        if location_elem:
            car['location'] = location_elem.get_text(strip=True)
        
        # Extract URL
        link_elem = listing.find('a', href=True)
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
                    
                    model = row.get('model', '').strip() or None
                    price_min = row.get('price_min', '').strip() or None
                    price_max = row.get('price_max', '').strip() or None
                    fuel_type = row.get('fuel_type', '').strip() or None
                    doors = row.get('doors', '').strip() or None
                    
                    # Build search URL
                    search_url = self.build_search_url(
                        brand=brand,
                        model=model,
                        price_min=price_min,
                        price_max=price_max,
                        fuel_type=fuel_type,
                        doors=doors
                    )
                    
                    # Scrape listings
                    cars = self.scrape_listing(search_url)
                    
                    # Add search criteria to each car
                    for car in cars:
                        car['search_brand'] = brand
                        car['search_model'] = model
                        car['search_criteria'] = {
                            'price_min': price_min,
                            'price_max': price_max,
                            'fuel_type': fuel_type,
                            'doors': doors
                        }
                    
                    all_cars.extend(cars)
                    
                    # Be polite - wait between requests
                    time.sleep(2)
        
        except FileNotFoundError:
            logger.error(f"Config file not found: {config_file}")
        except Exception as e:
            logger.error(f"Error reading config: {e}")
        
        return all_cars


def format_car_message(cars: List[Dict], keywords: List[str]) -> str:
    """Format car listings as a human-readable message with emojis"""
    
    if not cars:
        return "🚗 No cars found matching your criteria."
    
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
    
    logger.info(f"Searching for keywords: {keywords}")
    
    # Initialize scraper
    scraper = AutoScout24Scraper(keywords=keywords)
    
    # Scrape cars from config
    cars = scraper.scrape_from_config('search_config.csv')
    
    logger.info(f"Total cars found: {len(cars)}")
    
    # Save results
    if cars:
        save_results(cars)
        
        # Format message
        message = format_car_message(cars, keywords)
        print("\n" + message)
        
        # Send notification (will be implemented in notifier.py)
        try:
            from notifier import send_notification
            send_notification(message)
        except ImportError:
            logger.warning("Notifier module not found, skipping notification")
    else:
        logger.warning("No cars found")
    
    logger.info("Scraper finished")


if __name__ == "__main__":
    main()
