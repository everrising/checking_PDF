import requests
from bs4 import BeautifulSoup
from typing import Dict, List, Optional, Any
import time
from urllib.parse import urljoin, urlparse
import re

class WebScraper:
    def __init__(self, delay: float = 1.0):
        self.delay = delay
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9',
        })
        self.visited_urls = set()
    
    def fetch_page(self, url: str, max_retries: int = 3) -> Optional[str]:
        if url in self.visited_urls:
            return None
        
        for attempt in range(max_retries):
            try:
                time.sleep(self.delay)
                response = self.session.get(url, timeout=30)
                response.raise_for_status()
                response.encoding = 'utf-8'
                self.visited_urls.add(url)
                return response.text
            except requests.RequestException as e:
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)
                else:
                    print(f"Failed to fetch {url} after {max_retries} attempts: {e}")
                    return None
    
    def extract_text_from_html(self, html: str, url: str) -> Dict[str, Any]:
        soup = BeautifulSoup(html, 'html.parser')
        
        for script in soup(["script", "style", "nav", "header", "footer", "aside"]):
            script.decompose()
        
        title = soup.title.string if soup.title else ""
        
        meta_description = ""
        meta_tag = soup.find('meta', attrs={'name': 'description'})
        if meta_tag:
            meta_description = meta_tag.get('content', '')
        
        headings = []
        for i in range(1, 7):
            for heading in soup.find_all(f'h{i}'):
                headings.append({
                    'level': i,
                    'text': heading.get_text(strip=True)
                })
        
        paragraphs = []
        for p in soup.find_all('p'):
            text = p.get_text(strip=True)
            if text and len(text) > 10:
                paragraphs.append(text)
        
        lists = []
        for ul in soup.find_all('ul'):
            items = [li.get_text(strip=True) for li in ul.find_all('li')]
            if items:
                lists.append({'type': 'ul', 'items': items})
        
        for ol in soup.find_all('ol'):
            items = [li.get_text(strip=True) for li in ol.find_all('li')]
            if items:
                lists.append({'type': 'ol', 'items': items})
        
        tables = []
        for table in soup.find_all('table'):
            try:
                table_data = []
                rows = table.find_all('tr')
                for row in rows:
                    row_data = []
                    cells = row.find_all(['th', 'td'])
                    for cell in cells:
                        row_data.append(cell.get_text(strip=True))
                    if row_data:
                        table_data.append(row_data)
                if table_data:
                    tables.append(table_data)
            except:
                pass
        
        full_text = self._extract_structured_text(soup)
        
        return {
            'url': url,
            'title': title,
            'meta_description': meta_description,
            'headings': headings,
            'paragraphs': paragraphs,
            'lists': lists,
            'tables': tables,
            'full_text': full_text
        }
    
    def _extract_structured_text(self, soup: BeautifulSoup) -> str:
        text_parts = []
        
        for element in soup.find_all(['h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'p', 'li']):
            text = element.get_text(strip=True)
            if text:
                if element.name.startswith('h'):
                    text_parts.append(f"\n{'#' * int(element.name[1])} {text}\n")
                elif element.name == 'li':
                    text_parts.append(f"- {text}")
                else:
                    text_parts.append(text)
        
        return "\n".join(text_parts)
    
    def find_related_links(self, html: str, base_url: str, keywords: List[str] = None) -> List[str]:
        if keywords is None:
            keywords = ['format', 'submission', 'guideline', 'template', 'requirement', 
                       'style', 'paper', 'manuscript', 'instruction', 'author']
        
        soup = BeautifulSoup(html, 'html.parser')
        parsed_base = urlparse(base_url)
        related_links = set()
        
        for a in soup.find_all('a', href=True):
            href = a['href']
            link_text = a.get_text(strip=True).lower()
            
            full_url = urljoin(base_url, href)
            parsed_url = urlparse(full_url)
            
            if parsed_url.netloc != parsed_base.netloc:
                continue
            
            url_path = full_url.lower()
            has_keyword = any(kw.lower() in url_path or kw.lower() in link_text for kw in keywords)
            
            if has_keyword and full_url not in self.visited_urls:
                related_links.add(full_url)
        
        return list(related_links)
    
    def scrape_journal_format_requirements(self, base_url: str, max_depth: int = 2) -> Dict[str, Any]:
        print(f"Starting to scrape format requirements from: {base_url}")
        
        all_content = []
        urls_to_visit = [base_url]
        depth = 0
        
        while urls_to_visit and depth < max_depth:
            current_url = urls_to_visit.pop(0)
            
            if current_url in self.visited_urls:
                continue
            
            html = self.fetch_page(current_url)
            if not html:
                continue
            
            content = self.extract_text_from_html(html, current_url)
            all_content.append(content)
            
            if depth < max_depth - 1:
                related_links = self.find_related_links(html, current_url)
                for link in related_links:
                    if link not in urls_to_visit and link not in self.visited_urls:
                        urls_to_visit.append(link)
            
            depth += 1
        
        merged_content = self._merge_content(all_content)
        
        return {
            'base_url': base_url,
            'pages_scraped': len(all_content),
            'content': merged_content,
            'raw_pages': all_content
        }
    
    def _merge_content(self, all_content: List[Dict[str, Any]]) -> str:
        parts = []
        
        for content in all_content:
            parts.append(f"\n{'='*60}")
            parts.append(f"Source: {content['url']}")
            parts.append(f"{'='*60}\n")
            
            if content['title']:
                parts.append(f"Title: {content['title']}\n")
            
            if content['headings']:
                for heading in content['headings']:
                    parts.append(f"\n{'#' * heading['level']} {heading['text']}\n")
            
            if content['paragraphs']:
                parts.append("\n".join(content['paragraphs']))
            
            if content['lists']:
                for lst in content['lists']:
                    parts.append(f"\nList:\n")
                    for item in lst['items']:
                        parts.append(f"  - {item}")
            
            if content['tables']:
                for i, table in enumerate(content['tables']):
                    parts.append(f"\nTable {i+1}:")
                    for row in table:
                        parts.append(" | ".join(row))
        
        return "\n".join(parts)
    
    def close(self):
        self.session.close()
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
