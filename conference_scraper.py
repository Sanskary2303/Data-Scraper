import requests
from bs4 import BeautifulSoup
import re
import time
from typing import List, Dict, Optional
from urllib.parse import urljoin, urlparse
from github_collector import Speaker
from config2 import *
import os

class ConferenceScraper:
    """Scrapes speaker information from conference websites"""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
        
    def _get_page(self, url: str) -> Optional[BeautifulSoup]:
        """Fetch and parse a web page"""
        try:
            response = self.session.get(url, timeout=10)
            if response.status_code == 200:
                return BeautifulSoup(response.content, 'html.parser')
            else:
                print(f"Failed to fetch {url}: {response.status_code}")
                return None
        except Exception as e:
            print(f"Error fetching {url}: {e}")
            return None
    
    def _extract_email(self, text: str) -> str:
        """Extract email from text using regex patterns"""
        for pattern in EMAIL_PATTERNS:
            matches = re.findall(pattern, text)
            if matches:
                return matches[0] if isinstance(matches[0], str) else matches[0][0]
        return ""
    
    def _extract_github_profile(self, element, base_url: str) -> str:
        """Extract GitHub profile URL from element"""
        github_links = element.find_all('a', href=re.compile(r'github\.com'))
        for link in github_links:
            href = link.get('href', '')
            if '/github.com/' in href and not href.endswith('.git'):
                return href
        return ""
    
    def _clean_text(self, text: str) -> str:
        """Clean and normalize text"""
        return ' '.join(text.strip().split()) if text else ""
    
    def scrape_fosdem_speakers(self, url: str) -> List[Speaker]:
        """Scrape FOSDEM speaker pages"""
        speakers = []
        soup = self._get_page(url)
        
        if not soup:
            return speakers
        
        print(f"Scraping FOSDEM speakers from: {url}")
        
        # FOSDEM specific selectors
        speaker_elements = soup.find_all(['div', 'section'], class_=re.compile(r'speaker|person'))
        
        for element in speaker_elements:
            try:
                # Extract name
                name_elem = element.find(['h2', 'h3', 'h4', 'a'], class_=re.compile(r'name|speaker|person'))
                if not name_elem:
                    name_elem = element.find(['h2', 'h3', 'h4'])
                
                name = self._clean_text(name_elem.get_text()) if name_elem else ""
                
                if not name or len(name) < 3:
                    continue
                
                # Extract bio/description for project contribution
                bio_elem = element.find(['p', 'div'], class_=re.compile(r'bio|description|abstract'))
                bio = self._clean_text(bio_elem.get_text()) if bio_elem else ""
                
                # Extract affiliation
                affiliation_elem = element.find(['span', 'div', 'p'], class_=re.compile(r'company|affiliation|organization'))
                affiliation = self._clean_text(affiliation_elem.get_text()) if affiliation_elem else ""
                
                # Extract GitHub profile
                github_profile = self._extract_github_profile(element, url)
                
                # Extract email
                email = self._extract_email(str(element))
                
                speaker = Speaker(
                    full_name=name,
                    project_contribution=bio[:200] + "..." if len(bio) > 200 else bio,
                    github_profile=github_profile,
                    email=email,
                    affiliation=affiliation,
                    source_link=url
                )
                speakers.append(speaker)
                print(f"  Added FOSDEM speaker: {name}")
                
            except Exception as e:
                print(f"Error processing FOSDEM speaker element: {e}")
                continue
        
        return speakers
    
    def scrape_pycon_speakers(self, url: str) -> List[Speaker]:
        """Scrape PyCon speaker pages"""
        speakers = []
        soup = self._get_page(url)
        
        if not soup:
            return speakers
        
        print(f"Scraping PyCon speakers from: {url}")
        
        # PyCon specific selectors
        speaker_cards = soup.find_all(['div', 'article'], class_=re.compile(r'speaker|presenter|card'))
        
        for card in speaker_cards:
            try:
                # Extract name
                name_elem = card.find(['h1', 'h2', 'h3', 'a'], class_=re.compile(r'name|title|speaker'))
                if not name_elem:
                    name_elem = card.find(['h1', 'h2', 'h3'])
                
                name = self._clean_text(name_elem.get_text()) if name_elem else ""
                
                if not name or len(name) < 3:
                    continue
                
                # Extract talk title or bio
                talk_elem = card.find(['p', 'div', 'span'], class_=re.compile(r'talk|title|bio|description'))
                talk = self._clean_text(talk_elem.get_text()) if talk_elem else ""
                
                # Extract affiliation
                affiliation_elem = card.find(['span', 'div', 'p'], class_=re.compile(r'company|affiliation|org'))
                affiliation = self._clean_text(affiliation_elem.get_text()) if affiliation_elem else ""
                
                # Extract GitHub profile
                github_profile = self._extract_github_profile(card, url)
                
                # Extract email
                email = self._extract_email(str(card))
                
                speaker = Speaker(
                    full_name=name,
                    project_contribution=talk[:200] + "..." if len(talk) > 200 else talk,
                    github_profile=github_profile,
                    email=email,
                    affiliation=affiliation,
                    source_link=url
                )
                speakers.append(speaker)
                print(f"  Added PyCon speaker: {name}")
                
            except Exception as e:
                print(f"Error processing PyCon speaker element: {e}")
                continue
        
        return speakers
    
    def scrape_generic_speakers(self, url: str, conference_name: str) -> List[Speaker]:
        """Generic speaker scraper for other conferences"""
        speakers = []
        soup = self._get_page(url)
        
        if not soup:
            return speakers
        
        print(f"Scraping {conference_name} speakers from: {url}")
        
        # Generic selectors that work for most conference sites
        selectors = [
            'div.speaker',
            'div.presenter',
            'article.speaker',
            'div.person',
            'li.speaker',
            '.speaker-card',
            '.presenter-card',
            '.person-card'
        ]
        
        speaker_elements = []
        for selector in selectors:
            elements = soup.select(selector)
            if elements:
                speaker_elements = elements
                break
        
        # Fallback: look for any element with speaker-related text
        if not speaker_elements:
            speaker_elements = soup.find_all(['div', 'article', 'section'], 
                                           class_=re.compile(r'speaker|presenter|person|profile'))
        
        for element in speaker_elements:
            try:
                # Extract name - try multiple approaches
                name = ""
                name_selectors = ['h1', 'h2', 'h3', 'h4', '.name', '.speaker-name', '.presenter-name']
                
                for selector in name_selectors:
                    name_elem = element.select_one(selector)
                    if name_elem:
                        name = self._clean_text(name_elem.get_text())
                        break
                
                if not name or len(name) < 3:
                    continue
                
                # Extract bio/description
                bio_selectors = ['.bio', '.description', '.abstract', 'p']
                bio = ""
                for selector in bio_selectors:
                    bio_elem = element.select_one(selector)
                    if bio_elem:
                        bio = self._clean_text(bio_elem.get_text())
                        if len(bio) > 20:  # Only use if substantial content
                            break
                
                # Extract affiliation
                affiliation_selectors = ['.company', '.affiliation', '.organization', '.employer']
                affiliation = ""
                for selector in affiliation_selectors:
                    aff_elem = element.select_one(selector)
                    if aff_elem:
                        affiliation = self._clean_text(aff_elem.get_text())
                        break
                
                # Extract GitHub profile
                github_profile = self._extract_github_profile(element, url)
                
                # Extract email
                email = self._extract_email(str(element))
                
                speaker = Speaker(
                    full_name=name,
                    project_contribution=bio[:200] + "..." if len(bio) > 200 else bio,
                    github_profile=github_profile,
                    email=email,
                    affiliation=affiliation,
                    source_link=url
                )
                speakers.append(speaker)
                print(f"  Added {conference_name} speaker: {name}")
                
            except Exception as e:
                print(f"Error processing {conference_name} speaker element: {e}")
                continue
        
        return speakers
    
    def collect_speakers_from_conferences(self) -> List[Speaker]:
        """Main method to collect speakers from all configured conferences"""
        all_speakers = []
        
        for conference_name, url in CONFERENCE_URLS.items():
            print(f"\nScraping {conference_name}...")
            
            if 'fosdem' in url.lower():
                speakers = self.scrape_fosdem_speakers(url)
            elif 'pycon' in url.lower():
                speakers = self.scrape_pycon_speakers(url)
            else:
                speakers = self.scrape_generic_speakers(url, conference_name)
            
            all_speakers.extend(speakers)
            
            # Rate limiting
            delay = int(os.getenv('WEB_SCRAPING_DELAY', 2))
            time.sleep(delay)
        
        return all_speakers
