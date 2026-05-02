import requests
from bs4 import BeautifulSoup
from typing import Dict, List, Optional, Any, Tuple
import time
from urllib.parse import urljoin, urlparse, urlunparse
import re
import os
import json
import hashlib
from datetime import datetime, timedelta

class FormatRelevanceScorer:
    FORMAT_KEYWORDS = [
        'format', 'formatting', 'formats',
        'submission', 'submit', 'submissions',
        'guideline', 'guidelines', 'guide',
        'template', 'templates',
        'requirement', 'requirements', 'required',
        'style', 'styles', 'styling',
        'paper', 'papers', 'manuscript', 'manuscripts',
        'instruction', 'instructions',
        'author', 'authors', 'author guideline',
        'page limit', 'page limits',
        'word count', 'word limit',
        'font', 'fonts', 'font size',
        'margin', 'margins',
        'spacing', 'line spacing',
        'reference', 'references', 'citation', 'citations',
        'bibliography',
        'abstract', 'keywords',
        'introduction', 'conclusion',
        'appendix', 'supplementary',
        'figure', 'figures', 'table', 'tables',
        'equation', 'equations',
        'double column', 'single column', 'two column',
        'latex', 'overleaf', 'tex',
        'word document', 'docx', 'doc',
        'camera ready', 'camera-ready',
        'copyright', 'ccf',
    ]
    
    NEGATIVE_KEYWORDS = [
        'important date', 'deadline', 'important dates',
        'call for paper', 'call for papers', 'cfp',
        'registration', 'register',
        'program', 'schedule', 'tutorial', 'workshop',
        'keynote', 'speaker', 'panel',
        'venue', 'location', 'travel', 'accommodation',
        'committee', 'organizer', 'chair',
        'sponsor', 'sponsorship', 'exhibition',
        'award', 'prize', 'competition',
    ]
    
    @staticmethod
    def score_content_relevance(text: str, url: str = '') -> float:
        score = 0.0
        text_lower = text.lower()
        
        for keyword in FormatRelevanceScorer.FORMAT_KEYWORDS:
            count = text_lower.count(keyword.lower())
            if count > 0:
                score += count * 1.0
        
        for keyword in FormatRelevanceScorer.NEGATIVE_KEYWORDS:
            count = text_lower.count(keyword.lower())
            if count > 0:
                score -= count * 0.5
        
        url_lower = url.lower()
        for keyword in ['format', 'guideline', 'submission', 'instruction', 'author', 'template']:
            if keyword in url_lower:
                score += 5.0
        
        return max(0.0, score)
    
    @staticmethod
    def score_url_relevance(url: str) -> float:
        score = 0.0
        url_lower = url.lower()
        path_lower = urlparse(url).path.lower()
        
        positive_patterns = [
            (r'format', 5.0),
            (r'guideline', 5.0),
            (r'submission', 4.0),
            (r'instruction', 4.0),
            (r'template', 4.0),
            (r'requirement', 3.0),
            (r'author', 2.0),
            (r'style', 2.0),
            (r'call-for-papers|call_for_papers|cfp', -3.0),
            (r'deadline|important-date', -2.0),
            (r'registration', -2.0),
            (r'program|schedule', -1.0),
        ]
        
        for pattern, weight in positive_patterns:
            if re.search(pattern, url_lower):
                score += weight
        
        return score


class LLMContentClassifier:
    def __init__(self, llm_provider: str = None, api_key: str = None, model: str = None):
        self.llm_provider = llm_provider
        self.api_key = api_key
        self.model = model
        self.client = None
        
        if llm_provider and api_key:
            self._init_client()
    
    def _init_client(self):
        try:
            if self.llm_provider == 'openai':
                from openai import OpenAI
                self.client = OpenAI(api_key=self.api_key)
            elif self.llm_provider == 'dashscope':
                import dashscope
                dashscope.api_key = self.api_key
                self.client = dashscope
        except Exception as e:
            print(f"Warning: Failed to initialize LLM client: {e}")
            self.client = None
    
    def is_available(self) -> bool:
        return self.client is not None and self.llm_provider is not None
    
    def classify_content(self, content: str, url: str = '') -> Dict[str, Any]:
        if not self.is_available():
            return {
                'success': False,
                'reason': 'LLM not configured',
                'is_relevant': None,
                'confidence': 0.0
            }
        
        system_prompt = """你是一位学术论文格式要求分析专家。请判断以下网页内容是否包含学术期刊/会议的论文格式要求信息。

【判断标准】：
相关内容包括（但不限于）：
- 论文格式要求、排版规范
- 字体、字号、页边距要求
- 页面限制、字数限制
- 参考文献格式要求
- 图表、公式排版要求
- 作者指南、投稿指南
- 模板下载信息
- LaTeX/Word 格式要求

不相关内容包括：
- 会议日期、截稿日期
- 注册费用、报名信息
- 会议议程、日程安排
- 演讲嘉宾、主旨演讲
- 奖项、竞赛信息
- 赞助商信息

请以 JSON 格式输出：
{
    "is_relevant": true/false,
    "confidence": 0.0-1.0,
    "relevant_topics": ["列出相关的主题，如果有的话"],
    "irrelevant_topics": ["列出不相关的主题，如果有的话"],
    "reasoning": "简要说明判断理由"
}

只输出 JSON，不要输出其他内容。"""
        
        prompt = f"URL: {url}\n\n内容（前3000字符）：\n{content[:3000]}\n\n请判断以上内容是否与论文格式要求相关。"
        
        try:
            if self.llm_provider == 'openai':
                response = self.client.chat.completions.create(
                    model=self.model or 'gpt-3.5-turbo',
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": prompt}
                    ],
                    temperature=0.1,
                    max_tokens=500
                )
                result_text = response.choices[0].message.content
                
            elif self.llm_provider == 'dashscope':
                messages = [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt}
                ]
                response = self.client.Generation.call(
                    model=self.model or 'qwen-turbo',
                    messages=messages,
                    temperature=0.1,
                    max_tokens=500
                )
                if response.status_code == 200:
                    result_text = response.output.text
                else:
                    raise Exception(f"DashScope error: {response.code}")
            
            else:
                return {
                    'success': False,
                    'reason': 'Unknown provider',
                    'is_relevant': None,
                    'confidence': 0.0
                }
            
            json_start = result_text.find('{')
            json_end = result_text.rfind('}') + 1
            if json_start >= 0 and json_end > json_start:
                result = json.loads(result_text[json_start:json_end])
                result['success'] = True
                return result
            
            return {
                'success': False,
                'reason': 'Failed to parse LLM response',
                'raw_response': result_text[:200],
                'is_relevant': None,
                'confidence': 0.0
            }
            
        except Exception as e:
            return {
                'success': False,
                'reason': f'LLM error: {str(e)}',
                'is_relevant': None,
                'confidence': 0.0
            }


class CacheManager:
    def __init__(self, cache_dir: str, expire_days: int = 7):
        self.cache_dir = cache_dir
        self.expire_days = expire_days
        os.makedirs(cache_dir, exist_ok=True)
    
    def _get_cache_path(self, url: str) -> str:
        url_hash = hashlib.md5(url.encode()).hexdigest()
        return os.path.join(self.cache_dir, f'{url_hash}.json')
    
    def get(self, url: str) -> Optional[Dict[str, Any]]:
        cache_path = self._get_cache_path(url)
        if not os.path.exists(cache_path):
            return None
        
        try:
            with open(cache_path, 'r', encoding='utf-8') as f:
                cache_data = json.load(f)
            
            cached_time = datetime.fromisoformat(cache_data['timestamp'])
            if datetime.now() - cached_time > timedelta(days=self.expire_days):
                os.remove(cache_path)
                return None
            
            return cache_data['content']
        except:
            return None
    
    def set(self, url: str, content: Dict[str, Any]):
        cache_path = self._get_cache_path(url)
        try:
            cache_data = {
                'url': url,
                'timestamp': datetime.now().isoformat(),
                'content': content
            }
            with open(cache_path, 'w', encoding='utf-8') as f:
                json.dump(cache_data, f, ensure_ascii=False, indent=2)
        except:
            pass


class AdvancedWebScraper:
    def __init__(self, delay: float = 1.0, cache_dir: str = None, use_cache: bool = True,
                 llm_provider: str = None, llm_api_key: str = None, llm_model: str = None,
                 use_llm_classification: bool = True):
        self.delay = delay
        self.use_cache = use_cache
        self.visited_urls = set()
        self.use_llm_classification = use_llm_classification
        
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9,zh-CN;q=0.8,zh;q=0.7',
            'Accept-Encoding': 'gzip, deflate',
        })
        
        if cache_dir:
            self.cache_manager = CacheManager(cache_dir)
        else:
            self.cache_manager = None
        
        self.llm_classifier = None
        if use_llm_classification and llm_provider and llm_api_key:
            self.llm_classifier = LLMContentClassifier(
                llm_provider=llm_provider,
                api_key=llm_api_key,
                model=llm_model
            )
            print(f"LLM Content Classifier initialized: {llm_provider}")
        elif use_llm_classification:
            print("Note: LLM not configured, falling back to keyword-based classification")
    
    def fetch_page(self, url: str, max_retries: int = 3) -> Optional[str]:
        if url in self.visited_urls:
            return None
        
        if self.use_cache and self.cache_manager:
            cached = self.cache_manager.get(url)
            if cached and cached.get('html'):
                self.visited_urls.add(url)
                return cached['html']
        
        for attempt in range(max_retries):
            try:
                time.sleep(self.delay)
                
                response = self.session.get(url, timeout=30, allow_redirects=True)
                response.raise_for_status()
                
                if 'charset' in response.headers.get('content-type', ''):
                    response.encoding = response.apparent_encoding
                else:
                    response.encoding = 'utf-8'
                
                html = response.text
                
                if self.use_cache and self.cache_manager:
                    self.cache_manager.set(url, {'html': html, 'url': url})
                
                self.visited_urls.add(url)
                return html
                
            except requests.RequestException as e:
                if attempt < max_retries - 1:
                    wait_time = 2 ** attempt
                    print(f"Request failed, retrying in {wait_time}s... ({attempt + 1}/{max_retries})")
                    time.sleep(wait_time)
                else:
                    print(f"Failed to fetch {url} after {max_retries} attempts: {e}")
                    return None
        
        return None
    
    def extract_format_content(self, html: str, url: str) -> Dict[str, Any]:
        soup = BeautifulSoup(html, 'html.parser')
        
        for script in soup(["script", "style", "nav", "header", "footer", "aside"]):
            script.decompose()
        
        title = soup.title.string if soup.title else ""
        
        relevant_sections = self._find_relevant_sections(soup, url)
        
        all_paragraphs = []
        all_lists = []
        all_tables = []
        all_headings = []
        
        for section in relevant_sections:
            section_soup = BeautifulSoup(str(section), 'html.parser')
            
            for i in range(1, 7):
                for heading in section_soup.find_all(f'h{i}'):
                    text = heading.get_text(strip=True)
                    if text:
                        all_headings.append({
                            'level': i,
                            'text': text,
                            'relevance_score': FormatRelevanceScorer.score_content_relevance(text)
                        })
            
            for p in section_soup.find_all('p'):
                text = p.get_text(strip=True)
                if text and len(text) > 10:
                    all_paragraphs.append({
                        'text': text,
                        'relevance_score': FormatRelevanceScorer.score_content_relevance(text)
                    })
            
            for ul in section_soup.find_all('ul'):
                items = [li.get_text(strip=True) for li in ul.find_all('li')]
                if items:
                    list_text = ' '.join(items)
                    all_lists.append({
                        'type': 'ul',
                        'items': items,
                        'relevance_score': FormatRelevanceScorer.score_content_relevance(list_text)
                    })
            
            for ol in section_soup.find_all('ol'):
                items = [li.get_text(strip=True) for li in ol.find_all('li')]
                if items:
                    list_text = ' '.join(items)
                    all_lists.append({
                        'type': 'ol',
                        'items': items,
                        'relevance_score': FormatRelevanceScorer.score_content_relevance(list_text)
                    })
            
            for table in section_soup.find_all('table'):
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
                        table_text = ' '.join([' '.join(row) for row in table_data])
                        all_tables.append({
                            'data': table_data,
                            'relevance_score': FormatRelevanceScorer.score_content_relevance(table_text)
                        })
                except:
                    pass
        
        all_paragraphs.sort(key=lambda x: x['relevance_score'], reverse=True)
        all_lists.sort(key=lambda x: x['relevance_score'], reverse=True)
        all_tables.sort(key=lambda x: x['relevance_score'], reverse=True)
        all_headings.sort(key=lambda x: x['relevance_score'], reverse=True)
        
        structured_text = self._build_structured_text(
            all_headings, all_paragraphs, all_lists, all_tables, title, url
        )
        
        keyword_relevance = (
            sum(h['relevance_score'] for h in all_headings) +
            sum(p['relevance_score'] for p in all_paragraphs) +
            sum(l['relevance_score'] for l in all_lists)
        )
        
        llm_classification = None
        llm_relevance_boost = 0.0
        is_llm_relevant = None
        
        if self.llm_classifier and self.llm_classifier.is_available():
            print(f"  [LLM] Classifying content relevance for: {url[:60]}...")
            llm_classification = self.llm_classifier.classify_content(structured_text, url)
            
            if llm_classification.get('success'):
                is_llm_relevant = llm_classification.get('is_relevant', False)
                confidence = llm_classification.get('confidence', 0.0)
                
                if is_llm_relevant:
                    llm_relevance_boost = confidence * 30.0
                    print(f"  [LLM] ✓ Content is relevant (confidence: {confidence:.2f})")
                    if llm_classification.get('relevant_topics'):
                        print(f"  [LLM]   Relevant topics: {llm_classification['relevant_topics']}")
                else:
                    llm_relevance_boost = -confidence * 20.0
                    print(f"  [LLM] ✗ Content is NOT relevant (confidence: {confidence:.2f})")
                    if llm_classification.get('irrelevant_topics'):
                        print(f"  [LLM]   Irrelevant topics: {llm_classification['irrelevant_topics']}")
                    if llm_classification.get('reasoning'):
                        print(f"  [LLM]   Reasoning: {llm_classification['reasoning'][:100]}...")
            else:
                print(f"  [LLM] Classification failed: {llm_classification.get('reason', 'Unknown')}")
        
        total_relevance = keyword_relevance + llm_relevance_boost
        total_relevance = max(0.0, total_relevance)
        
        if is_llm_relevant is not None:
            has_relevant_content = is_llm_relevant and total_relevance > 10.0
        else:
            has_relevant_content = total_relevance > 5.0
        
        return {
            'url': url,
            'title': title,
            'headings': all_headings,
            'paragraphs': [p['text'] for p in all_paragraphs],
            'lists': all_lists,
            'tables': [t['data'] for t in all_tables],
            'full_text': structured_text,
            'relevance_score': total_relevance,
            'keyword_relevance': keyword_relevance,
            'llm_relevance_boost': llm_relevance_boost,
            'llm_classification': llm_classification,
            'has_relevant_content': has_relevant_content
        }
    
    def _find_relevant_sections(self, soup: BeautifulSoup, url: str) -> List[Any]:
        sections = []
        
        main_content = soup.find('main') or soup.find(id='main') or soup.find(class_='main')
        if main_content:
            sections.append(main_content)
        
        content_selectors = [
            'article',
            '[role="main"]',
            '.content',
            '#content',
            '.container',
            '.post',
            '.page-content',
        ]
        
        for selector in content_selectors:
            elements = soup.select(selector)
            for element in elements:
                if element not in sections:
                    sections.append(element)
        
        if not sections:
            body = soup.find('body')
            if body:
                sections.append(body)
        
        return sections
    
    def _build_structured_text(self, headings: List[Dict], paragraphs: List[Dict], 
                                 lists: List[Dict], tables: List[Dict],
                                 title: str, url: str) -> str:
        parts = []
        
        parts.append(f"{'='*60}")
        parts.append(f"Source URL: {url}")
        parts.append(f"Title: {title}")
        parts.append(f"{'='*60}\n")
        
        high_score_paragraphs = [p for p in paragraphs if isinstance(p, dict) and p.get('relevance_score', 0) > 2.0]
        for p in high_score_paragraphs[:50]:
            parts.append(p['text'])
            parts.append('')
        
        if not high_score_paragraphs and paragraphs:
            for p in paragraphs[:30]:
                text = p['text'] if isinstance(p, dict) else p
                parts.append(text)
                parts.append('')
        
        high_score_lists = [l for l in lists if l.get('relevance_score', 0) > 1.0]
        for lst in high_score_lists[:20]:
            parts.append("\nList:")
            for item in lst['items']:
                parts.append(f"  - {item}")
        
        for table in tables[:5]:
            parts.append("\nTable:")
            for row in table['data']:
                parts.append(" | ".join(row))
        
        return "\n".join(parts)
    
    def find_relevant_links(self, html: str, base_url: str) -> List[Tuple[str, float]]:
        soup = BeautifulSoup(html, 'html.parser')
        parsed_base = urlparse(base_url)
        base_domain = parsed_base.netloc
        
        related_links = []
        
        for a in soup.find_all('a', href=True):
            href = a['href']
            link_text = a.get_text(strip=True)
            
            if href.startswith('#') or href.startswith('mailto:') or href.startswith('tel:'):
                continue
            
            try:
                full_url = urljoin(base_url, href)
                parsed_url = urlparse(full_url)
                
                if parsed_url.netloc != base_domain:
                    continue
                
                url_score = FormatRelevanceScorer.score_url_relevance(full_url)
                text_score = FormatRelevanceScorer.score_content_relevance(link_text)
                total_score = url_score + text_score
                
                if total_score > 0 and full_url not in self.visited_urls:
                    if not any(link[0] == full_url for link in related_links):
                        related_links.append((full_url, total_score))
                        
            except Exception as e:
                continue
        
        related_links.sort(key=lambda x: x[1], reverse=True)
        
        return related_links
    
    def scrape_journal_format_requirements(self, base_url: str, max_depth: int = 3, 
                                             max_pages: int = 10) -> Dict[str, Any]:
        print(f"\n{'='*60}")
        print(f"Starting to scrape format requirements from: {base_url}")
        print(f"{'='*60}")
        
        all_content = []
        urls_to_visit = [(base_url, FormatRelevanceScorer.score_url_relevance(base_url) + 10.0)]
        
        depth = 0
        pages_scraped = 0
        
        while urls_to_visit and depth < max_depth and pages_scraped < max_pages:
            current_url, score = urls_to_visit.pop(0)
            
            if current_url in self.visited_urls:
                continue
            
            print(f"\n[{pages_scraped + 1}/{max_pages}] Scraping: {current_url}")
            print(f"    Relevance score: {score:.1f}")
            
            html = self.fetch_page(current_url)
            if not html:
                print(f"    ⚠️ Failed to fetch page")
                continue
            
            content = self.extract_format_content(html, current_url)
            pages_scraped += 1
            
            print(f"    Content relevance: {content['relevance_score']:.1f}")
            print(f"    Has relevant content: {content['has_relevant_content']}")
            
            if content['has_relevant_content'] or content['relevance_score'] > 10.0:
                all_content.append(content)
                print(f"    ✅ Added to relevant content")
            else:
                print(f"    ⚠️ Low relevance, skipping")
            
            if depth < max_depth - 1 and pages_scraped < max_pages:
                new_links = self.find_relevant_links(html, current_url)
                
                for link_url, link_score in new_links:
                    if link_score > 1.0:
                        already_queued = any(q[0] == link_url for q in urls_to_visit)
                        if not already_queued and link_url not in self.visited_urls:
                            urls_to_visit.append((link_url, link_score))
                
                urls_to_visit.sort(key=lambda x: x[1], reverse=True)
            
            depth += 1
        
        all_content.sort(key=lambda x: x['relevance_score'], reverse=True)
        
        merged_content = self._merge_relevant_content(all_content)
        
        total_relevance = sum(c['relevance_score'] for c in all_content)
        
        print(f"\n{'='*60}")
        print(f"Scraping Summary:")
        print(f"  - Pages scraped: {pages_scraped}")
        print(f"  - Relevant pages found: {len(all_content)}")
        print(f"  - Total relevance score: {total_relevance:.1f}")
        print(f"  - Merged content length: {len(merged_content)} chars")
        print(f"{'='*60}")
        
        return {
            'base_url': base_url,
            'pages_scraped': pages_scraped,
            'relevant_pages': len(all_content),
            'total_relevance': total_relevance,
            'content': merged_content,
            'raw_pages': all_content,
            'success': len(all_content) > 0 and total_relevance > 20.0
        }
    
    def _merge_relevant_content(self, all_content: List[Dict[str, Any]]) -> str:
        if not all_content:
            return ""
        
        parts = []
        
        parts.append("=" * 80)
        parts.append("SCRAPED JOURNAL FORMAT REQUIREMENTS")
        parts.append("=" * 80)
        parts.append("")
        
        for i, content in enumerate(all_content[:5]):
            if content['relevance_score'] < 5.0:
                continue
            
            parts.append(f"\n{'='*60}")
            parts.append(f"Source [{i+1}]: {content['url']}")
            parts.append(f"Title: {content['title']}")
            parts.append(f"Relevance Score: {content['relevance_score']:.1f}")
            parts.append(f"{'='*60}\n")
            
            relevant_headings = [h for h in content['headings'] if h['relevance_score'] > 0.5]
            for heading in relevant_headings[:10]:
                parts.append(f"\n{'#' * heading['level']} {heading['text']}\n")
            
            if content.get('full_text'):
                text_lines = content['full_text'].split('\n')
                relevant_lines = [line for line in text_lines if len(line.strip()) > 20]
                parts.extend(relevant_lines[:100])
        
        return "\n".join(parts)
    
    def close(self):
        self.session.close()
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()


WebScraper = AdvancedWebScraper
