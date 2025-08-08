#!/usr/bin/env python3
"""
Conference Discovery - Automatically find and scrape current/upcoming conferences

This module discovers tech conferences and extracts speaker information.
"""

import requests
from bs4 import BeautifulSoup, Tag
import re
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple, Union, Any
import time
from urllib.parse import urljoin, urlparse
from github_collector import Speaker
import json

class ConferenceDiscovery:
    """Discover and scrape current/upcoming tech conferences"""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
        
        # Conference listing sites to check
        self.conference_listing_sites = {
            'Eventbrite Tech': 'https://www.eventbrite.com/d/online/technology--events/',
            'Meetup Tech': 'https://www.meetup.com/find/?keywords=technology&source=EVENTS',
            'Conferences.IO': 'https://conferences.io/',
            'PaperCall.io': 'https://www.papercall.io/events',
            'Lanyrd': 'http://lanyrd.com/topics/technology/',
            'Sessionize': 'https://sessionize.com/events',
            'DevEvents': 'https://dev.events/',
            'TechConferences': 'https://techconferences.org/'
        }
        
        # Known conference domains and patterns
        self.known_conference_patterns = [
            r'.*conf\.org',
            r'.*conference\.org',
            r'.*summit\..*',
            r'.*meetup\.com',
            r'.*events\..*',
            r'.*fest\..*',
            r'.*con\..*'
        ]
        
        # Conference keywords to identify tech events
        self.tech_keywords = [
            'tech', 'technology', 'developer', 'programming', 'software',
            'open source', 'devops', 'cloud', 'ai', 'machine learning',
            'javascript', 'python', 'react', 'vue', 'angular', 'node',
            'kubernetes', 'docker', 'aws', 'azure', 'gcp', 'linux',
            'security', 'blockchain', 'data', 'mobile', 'web', 'frontend',
            'backend', 'fullstack', 'api', 'microservices', 'serverless'
        ]
    
    def discover_conferences_from_listings(self) -> List[Dict]:
        """Discover conferences from conference listing websites"""
        discovered_conferences = []
        
        print("🔍 Discovering conferences from listing sites...")
        
        for site_name, url in self.conference_listing_sites.items():
            try:
                print(f"  Checking {site_name}...")
                conferences = self._scrape_conference_listing(url, site_name)
                discovered_conferences.extend(conferences)
                time.sleep(2)  # Be respectful with requests
            except Exception as e:
                print(f"    Error checking {site_name}: {e}")
                continue
        
        return discovered_conferences
    
    def _scrape_conference_listing(self, url: str, site_name: str) -> List[Dict]:
        """Scrape a conference listing site"""
        conferences = []
        
        try:
            response = self.session.get(url, timeout=10)
            if response.status_code != 200:
                return conferences
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Different scraping strategies based on site
            if 'eventbrite' in url:
                conferences = self._scrape_eventbrite(soup, url)
            elif 'papercall' in url:
                conferences = self._scrape_papercall(soup, url)
            elif 'conferences.io' in url:
                conferences = self._scrape_conferences_io(soup, url)
            elif 'dev.events' in url:
                conferences = self._scrape_dev_events(soup, url)
            else:
                conferences = self._scrape_generic_conference_listing(soup, url)
            
            print(f"    Found {len(conferences)} conferences from {site_name}")
            
        except Exception as e:
            print(f"    Error scraping {site_name}: {e}")
        
        return conferences
    
    def _scrape_eventbrite(self, soup: BeautifulSoup, base_url: str) -> List[Dict]:
        """Scrape Eventbrite tech events"""
        conferences = []
        
        # Eventbrite uses specific selectors for event cards
        event_cards = soup.find_all(['div', 'article'], class_=re.compile(r'event.*card|card.*event'))
        
        for card in event_cards[:20]:  # Limit to first 20 events
            try:
                # Type check for Tag
                if not isinstance(card, Tag):
                    continue
                    
                title_elem = card.find(['h1', 'h2', 'h3', 'a'], class_=re.compile(r'title|name|event'))
                if not title_elem or not isinstance(title_elem, Tag):
                    continue
                
                title = title_elem.get_text().strip()
                
                # Check if it's a tech conference
                if not self._is_tech_conference(title):
                    continue
                
                # Get event URL
                link_elem = title_elem if title_elem.name == 'a' else card.find('a')
                event_url = ''
                if isinstance(link_elem, Tag) and link_elem.get('href'):
                    href_val = link_elem.get('href')
                    if isinstance(href_val, str):
                        event_url = urljoin(base_url, href_val)
                
                # Get date
                date_elem = card.find(['span', 'div', 'time'], class_=re.compile(r'date|time'))
                date_text = date_elem.get_text().strip() if isinstance(date_elem, Tag) else ''
                
                conferences.append({
                    'name': title,
                    'url': event_url,
                    'date': date_text,
                    'source': 'Eventbrite',
                    'type': 'discovered'
                })
                
            except Exception as e:
                continue
        
        return conferences
    
    def _scrape_papercall(self, soup: BeautifulSoup, base_url: str) -> List[Dict]:
        """Scrape PaperCall.io events"""
        conferences = []
        
        # PaperCall has event listings in specific format
        event_items = soup.find_all(['div', 'li'], class_=re.compile(r'event|conference|cfp'))
        
        for item in event_items[:15]:
            try:
                if not isinstance(item, Tag):
                    continue
                    
                title_elem = item.find(['h2', 'h3', 'a'], class_=re.compile(r'title|name'))
                if not isinstance(title_elem, Tag):
                    continue
                
                title = title_elem.get_text().strip()
                
                if self._is_tech_conference(title):
                    link = item.find('a')
                    event_url = ''
                    if isinstance(link, Tag) and link.get('href'):
                        href_val = link.get('href')
                        if isinstance(href_val, str):
                            event_url = urljoin(base_url, href_val)
                    
                    # Look for deadline or event date
                    date_elem = item.find(['span', 'div'], class_=re.compile(r'date|deadline'))
                    date_text = date_elem.get_text().strip() if isinstance(date_elem, Tag) else ''
                    
                    conferences.append({
                        'name': title,
                        'url': event_url,
                        'date': date_text,
                        'source': 'PaperCall.io',
                        'type': 'call_for_papers'
                    })
            except:
                continue
        
        return conferences
    
    def _scrape_conferences_io(self, soup: BeautifulSoup, base_url: str) -> List[Dict]:
        """Scrape conferences.io"""
        conferences = []
        
        # Conferences.io typically lists conferences in a structured format
        event_items = soup.find_all(['div', 'article', 'li'], class_=re.compile(r'conference|event'))
        
        for item in event_items[:20]:
            try:
                if not isinstance(item, Tag):
                    continue
                    
                title_elem = item.find(['h1', 'h2', 'h3', 'a'])
                if not isinstance(title_elem, Tag):
                    continue
                
                title = title_elem.get_text().strip()
                
                if self._is_tech_conference(title):
                    link = item.find('a')
                    event_url = ''
                    if isinstance(link, Tag) and link.get('href'):
                        href_val = link.get('href')
                        if isinstance(href_val, str):
                            event_url = urljoin(base_url, href_val)
                    
                    # Look for date information
                    date_elem = item.find(['span', 'div', 'time'], class_=re.compile(r'date|when'))
                    date_text = date_elem.get_text().strip() if isinstance(date_elem, Tag) else ''
                    
                    conferences.append({
                        'name': title,
                        'url': event_url,
                        'date': date_text,
                        'source': 'Conferences.io',
                        'type': 'listing'
                    })
            except:
                continue
        
        return conferences
    
    def _scrape_dev_events(self, soup: BeautifulSoup, base_url: str) -> List[Dict]:
        """Scrape dev.events"""
        conferences = []
        
        # Dev.events typically lists conferences in a clean format
        event_items = soup.find_all(['div', 'article'], class_=re.compile(r'event|conference'))
        
        for item in event_items[:20]:
            try:
                if not isinstance(item, Tag):
                    continue
                    
                title_elem = item.find(['h1', 'h2', 'h3'])
                if not isinstance(title_elem, Tag):
                    continue
                
                title = title_elem.get_text().strip()
                
                if self._is_tech_conference(title):
                    link = item.find('a')
                    event_url = ''
                    if isinstance(link, Tag) and link.get('href'):
                        href_val = link.get('href')
                        if isinstance(href_val, str):
                            event_url = urljoin(base_url, href_val)
                    
                    conferences.append({
                        'name': title,
                        'url': event_url,
                        'date': '',
                        'source': 'dev.events',
                        'type': 'listing'
                    })
            except:
                continue
        
        return conferences
    
    def _scrape_generic_conference_listing(self, soup: BeautifulSoup, base_url: str) -> List[Dict]:
        """Generic conference listing scraper"""
        conferences = []
        
        # Look for common patterns in conference listings
        selectors = [
            'h1, h2, h3',  # Headings that might be conference names
            'a[href*="conf"]',  # Links containing "conf"
            'a[href*="event"]',  # Links containing "event"
            '.event, .conference',  # Elements with event/conference classes
        ]
        
        found_items = []
        for selector in selectors:
            items = soup.select(selector)
            found_items.extend(items[:10])  # Limit each selector
        
        for item in found_items:
            try:
                if not isinstance(item, Tag):
                    continue
                    
                text = item.get_text().strip()
                if len(text) > 100 or len(text) < 5:  # Skip very long or very short text
                    continue
                
                if self._is_tech_conference(text):
                    href = item.get('href') if item.name == 'a' else ''
                    event_url = ''
                    if isinstance(href, str):
                        event_url = urljoin(base_url, href)
                    
                    conferences.append({
                        'name': text,
                        'url': event_url,
                        'date': '',
                        'source': urlparse(base_url).netloc,
                        'type': 'generic'
                    })
            except:
                continue
        
        return conferences[:10]  # Limit results
    
    def _is_tech_conference(self, text: str) -> bool:
        """Check if text indicates a tech conference"""
        text_lower = text.lower()
        
        # Check for tech keywords
        for keyword in self.tech_keywords:
            if keyword in text_lower:
                return True
        
        # Check for conference indicators
        conference_indicators = [
            'conference', 'summit', 'meetup', 'symposium', 'workshop',
            'bootcamp', 'hackathon', 'expo', 'convention', 'fest'
        ]
        
        for indicator in conference_indicators:
            if indicator in text_lower:
                # Also check if it has tech-related words nearby
                for keyword in self.tech_keywords[:10]:  # Check main tech keywords
                    if keyword in text_lower:
                        return True
        
        return False
    
    def scrape_discovered_conferences(self, conferences: List[Dict]) -> List[Speaker]:
        """Scrape speaker information from discovered conferences"""
        all_speakers = []
        
        print(f"\n🎤 Scraping speakers from {len(conferences)} discovered conferences...")
        
        for conf in conferences:
            try:
                conf_url = conf.get('url', '')
                if not conf_url or not conf_url.startswith('http'):
                    continue
                
                print(f"  Processing: {conf['name'][:50]}...")
                speakers = self._scrape_conference_speakers(conf_url, conf['name'])
                
                if speakers:
                    all_speakers.extend(speakers)
                    print(f"    Found {len(speakers)} speakers")
                else:
                    print(f"    No speakers found")
                
                time.sleep(2)  # Rate limiting
                
            except Exception as e:
                print(f"    Error processing {conf['name']}: {e}")
                continue
        
        return all_speakers
    
    def _scrape_conference_speakers(self, url: str, conf_name: str) -> List[Speaker]:
        """Scrape speakers from a conference website"""
        speakers = []
        
        try:
            # Try to find speaker pages
            speaker_urls = self._find_speaker_pages(url)
            
            for speaker_url in speaker_urls[:3]:  # Limit to 3 speaker pages per conference
                page_speakers = self._extract_speakers_from_page(speaker_url, conf_name)
                speakers.extend(page_speakers)
                time.sleep(1)
        
        except Exception as e:
            print(f"      Error scraping speakers from {url}: {e}")
        
        return speakers[:10]  # Limit speakers per conference
    
    def _find_speaker_pages(self, base_url: str) -> List[str]:
        """Find speaker/program pages on a conference website"""
        speaker_urls = []
        
        try:
            response = self.session.get(base_url, timeout=10)
            if response.status_code != 200:
                return speaker_urls
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Look for links that might lead to speaker pages
            speaker_keywords = ['speaker', 'program', 'agenda', 'schedule', 'presenter', 'talk']
            
            links = soup.find_all('a', href=True)
            for link in links:
                if not isinstance(link, Tag):
                    continue
                    
                href_val = link.get('href')
                if not isinstance(href_val, str):
                    continue
                    
                href = href_val.lower()
                text = link.get_text().lower()
                
                # Check if link or text contains speaker-related keywords
                for keyword in speaker_keywords:
                    if keyword in href or keyword in text:
                        full_url = urljoin(base_url, href_val)
                        if full_url not in speaker_urls:
                            speaker_urls.append(full_url)
                        break
        
        except Exception as e:
            print(f"        Error finding speaker pages: {e}")
        
        return speaker_urls[:5]  # Limit to 5 speaker pages
    
    def _extract_speakers_from_page(self, url: str, conf_name: str) -> List[Speaker]:
        """Extract speaker information from a page"""
        speakers = []
        
        try:
            response = self.session.get(url, timeout=10)
            if response.status_code != 200:
                return speakers
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Look for speaker information
            speaker_selectors = [
                '.speaker',
                '.presenter', 
                '.person',
                '[class*="speaker"]',
                '[class*="presenter"]'
            ]
            
            speaker_elements = []
            for selector in speaker_selectors:
                elements = soup.select(selector)
                speaker_elements.extend(elements)
            
            # If no specific speaker elements, look for name patterns
            if not speaker_elements:
                # Look for headings that might be speaker names
                headings = soup.find_all(['h1', 'h2', 'h3', 'h4'])
                for heading in headings:
                    if isinstance(heading, Tag):
                        text = heading.get_text().strip()
                        if self._looks_like_person_name(text):
                            speaker_elements.append(heading.parent or heading)
            
            # Extract speaker information
            for element in speaker_elements[:15]:  # Limit per page
                try:
                    if isinstance(element, Tag):
                        speaker = self._extract_speaker_info(element, conf_name, url)
                        if speaker:
                            speakers.append(speaker)
                except:
                    continue
        
        except Exception as e:
            print(f"        Error extracting speakers: {e}")
        
        return speakers
    
    def _extract_speaker_info(self, element: Tag, conf_name: str, source_url: str) -> Optional[Speaker]:
        """Extract speaker information from an element"""
        try:
            # Get name
            name_elem = element.find(['h1', 'h2', 'h3', 'h4']) or element
            if not isinstance(name_elem, Tag):
                return None
                
            name = name_elem.get_text().strip()
            
            if not self._looks_like_person_name(name) or len(name) < 3:
                return None
            
            # Get bio/description
            bio_elem = element.find(['p', 'div'], class_=re.compile(r'bio|description|abstract'))
            bio = bio_elem.get_text().strip() if isinstance(bio_elem, Tag) else ''
            
            # Get company/affiliation
            company_elem = element.find(['span', 'div'], class_=re.compile(r'company|affiliation|org'))
            company = company_elem.get_text().strip() if isinstance(company_elem, Tag) else ''
            
            # Look for GitHub profile
            github_link = element.find('a', href=re.compile(r'github\.com'))
            github_url = ''
            if isinstance(github_link, Tag):
                href_val = github_link.get('href')
                if isinstance(href_val, str):
                    github_url = href_val
            
            # Look for email
            email_pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
            email_match = re.search(email_pattern, str(element))
            email = email_match.group(0) if email_match else ''
            
            return Speaker(
                full_name=name,
                project_contribution=f"Speaker at {conf_name}" + (f": {bio[:100]}..." if bio else ""),
                github_profile=github_url,
                email=email,
                affiliation=company,
                source_link=source_url
            )
        
        except Exception as e:
            return None
    
    def _looks_like_person_name(self, text: str) -> bool:
        """Check if text looks like a person's name"""
        if not text or len(text) < 3 or len(text) > 50:
            return False
        
        # Basic heuristics for person names
        words = text.split()
        if len(words) < 1 or len(words) > 4:
            return False
        
        # Check for common non-name patterns
        exclude_patterns = [
            r'^\d+',  # Starts with number
            r'@',     # Contains @
            r'http',  # Contains http
            r'\.com', # Contains .com
        ]
        
        for pattern in exclude_patterns:
            if re.search(pattern, text.lower()):
                return False
        
        return True
    
    def save_discovered_conferences(self, conferences: List[Dict], filename: str = 'discovered_conferences.json'):
        """Save discovered conferences to a file"""
        try:
            with open(filename, 'w') as f:
                json.dump(conferences, f, indent=2)
            print(f"💾 Saved {len(conferences)} discovered conferences to {filename}")
        except Exception as e:
            print(f"Error saving conferences: {e}")

def main():
    """Main conference discovery function"""
    print("🔍 Conference Discovery Tool\n")
    
    discovery = ConferenceDiscovery()
    
    # Discover conferences
    conferences = discovery.discover_conferences_from_listings()
    
    if conferences:
        print(f"\n✅ Discovered {len(conferences)} conferences")
        
        # Save discovered conferences
        discovery.save_discovered_conferences(conferences)
        
        # Show sample of discovered conferences
        print("\n📋 Sample of discovered conferences:")
        for i, conf in enumerate(conferences[:10], 1):
            print(f"  {i:2d}. {conf['name'][:60]}... ({conf['source']})")
        
        # Ask if user wants to scrape speakers
        if len(conferences) > 0:
            print(f"\n🎤 Found {len(conferences)} conferences to check for speakers")
            response = input("Scrape speakers from these conferences? (y/N): ")
            
            if response.lower() == 'y':
                speakers = discovery.scrape_discovered_conferences(conferences)
                
                if speakers:
                    # Save speakers to CSV
                    import pandas as pd
                    from datetime import datetime
                    
                    speaker_data = [speaker.to_dict() for speaker in speakers]
                    df = pd.DataFrame(speaker_data)
                    
                    filename = f"discovered_conference_speakers_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
                    df.to_csv(filename, index=False)
                    
                    print(f"\n🎉 Found {len(speakers)} speakers from discovered conferences!")
                    print(f"💾 Saved to: {filename}")
                else:
                    print("\n❌ No speakers found from discovered conferences")
    else:
        print("❌ No conferences discovered")

if __name__ == "__main__":
    main()
