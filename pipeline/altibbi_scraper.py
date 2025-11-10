# altibbi_scraper.py
import sys
import asyncio
import aiohttp
from bs4 import BeautifulSoup
from urllib.parse import urljoin
import json
import time
import hashlib
import aiofiles
from asyncio import Semaphore
import re
import html
import os


START_PAGES = [
    "https://altibbi.com/%D8%A7%D8%AE%D8%A8%D8%A7%D8%B1-%D8%B7%D8%A8%D9%8A%D8%A9",
    "https://altibbi.com/%D9%85%D9%82%D8%A7%D9%84%D8%A7%D8%AA-%D8%B7%D8%A8%D9%8A%D8%A9"
]

CONCURRENCY = 6
RATE_DELAY = 0.5  
OUTPUT_FILE = "data/scraped_articles.jsonl"
VISITED_URLS_FILE = "data/visited_urls.json"
MAX_ARTICLES = int(sys.argv[1]) if len(sys.argv) > 1 else None  # None = unlimited

# Article partitioning configuration
ENABLE_ARTICLE_PARTITIONING = True  # Set to True to partition articles into sections
MAX_CHUNK_SIZE = 800  # Maximum characters per chunk (adjust based on your needs)
MIN_CHUNK_SIZE = 200  # Minimum characters per chunk
CHUNK_OVERLAP = 100  # Overlap between chunks to maintain context
# =============================================================================

sem = Semaphore(CONCURRENCY)



async def fetch(session, url, retries=3, delay=1):
    async with sem:
        for attempt in range(retries):
            try:
                start_time = time.time()
                async with session.get(url, timeout=30) as r:
                    content = await r.text()
                    
                elapsed = time.time() - start_time
                dynamic_delay = max(RATE_DELAY, 0.5 * elapsed)
                await asyncio.sleep(dynamic_delay)
                
                return content
            except Exception as e:
                print(f"Fetch attempt {attempt+1} failed for {url}: {e}")
                if attempt < retries - 1:
                    await asyncio.sleep(delay * (2 ** attempt))
        
        print(f"Failed to fetch {url} after {retries} attempts")
        return None
        
async def save_article(f, article_data, visited_urls):
    """Save article to file and update visited URLs checkpoint"""
    await f.write(json.dumps(article_data, ensure_ascii=False) + "\n")
    await f.flush()  # ensure it's written to disk
    
    visited_urls.add(article_data.get("url", ""))
    with open(VISITED_URLS_FILE, "w", encoding="utf-8") as ufile:
        json.dump(list(visited_urls), ufile)

def load_visited_urls():
    """Load previously visited URLs from checkpoint file"""
    if os.path.exists(VISITED_URLS_FILE):
        try:
            with open(VISITED_URLS_FILE, "r", encoding="utf-8") as ufile:
                return set(json.load(ufile))
        except Exception as e:
            print(f"Error loading visited URLs: {e}")
            return set()
    return set()

def extract_id_from_url(url: str) -> str:
    """Extract ID from the end of altibbi URLs"""
    try:
        # Split by '-' and get the last part, then extract digits
        parts = url.split('-')
        if parts:
            last_part = parts[-1]
            # Extract digits from the last part (could have query params or fragments)
            id_match = re.search(r'(\d+)', last_part)
            if id_match:
                return id_match.group(1)
    except Exception as e:
        print(f"Error extracting ID from URL {url}: {e}")
    return ""

def clean_text(text: str) -> str:
    text = html.unescape(text)
    
    # Remove reference markers
    text = re.sub(r"\[\d+\]", "", text)
    
    # Remove URLs 
    text = re.sub(r"http\S+", "", text)
    
    # Replace line breaks with space and normalize spaces
    text = re.sub(r"\s+", " ", text).strip()
    
    return text

def extract_articles_from_listing_page(html, base_url):
    """
    Extract article information directly from listing page <article> tags
    Handles both regular articles and news articles with different HTML structures
    """
    soup = BeautifulSoup(html, "html.parser")
    articles = []
    
    # Regular articles (medical articles section)
    article_containers = soup.find_all("article", class_="article-item-container")
    
    for article in article_containers:
        try:
            title_link = article.find("a", class_="id-32-1 d-block")
            if not title_link:
                continue
            title = title_link.find("h2", class_="article-title")
            title_text = title.get_text(strip=True) if title else ""
            article_url = urljoin(base_url, title_link.get("href", ""))
            category_element = article.find("a", class_="subcategory-label id-32-5")
            category_text = category_element.get_text(strip=True) if category_element else ""
            if title_text and article_url:
                extracted_id = extract_id_from_url(article_url)
                articles.append({
                    "title": title_text,
                    "url": article_url,
                    "category": category_text,
                    "article_id": extracted_id
                })
                
        except Exception as e:
            print(f"Error parsing regular article: {e}")
            continue
    
    # News articles (medical news section) - Different structure
    news_containers = soup.find_all("article", class_=lambda x: x and ("news-article-item-container" in x))
    
    for news_article in news_containers:
        try:
            # News articles use id-31-1 instead of id-32-1
            title_link = news_article.find("a", class_="id-31-1 d-block")
            if not title_link:
                continue
            
            # News articles have different title classes
            title = (title_link.find("h2", class_="news-article-title") or 
                    title_link.find("h2", class_="news-article-title-first"))
            
            title_text = title.get_text(strip=True) if title else ""
            article_url = urljoin(base_url, title_link.get("href", ""))
            
            # News articles have different category structure
            category_element = (news_article.find("a", class_="subcategory-label-first id-31-6") or
                              news_article.find("a", class_="subcategory-label id-32-5"))
            category_text = category_element.get_text(strip=True) if category_element else "أخبار طبية"
            
            if title_text and article_url:
                extracted_id = extract_id_from_url(article_url)
                articles.append({
                    "title": title_text,
                    "url": article_url,
                    "category": category_text,
                    "article_id": extracted_id
                })
                
        except Exception as e:
            print(f"Error parsing news article: {e}")
            continue
    
    return articles

def generate_pagination_urls(base_url, max_pages=1000):
    """
    Generate pagination URLs for the given base URL
    Format: https://altibbi.com/مقالات-طبية?page=2
    Dynamically adjustable up to reasonable limits
    """
    pagination_urls = []
    
    pagination_urls.append(base_url)
    
    for page_num in range(2, max_pages + 1):
        if "?" in base_url:
            paginated_url = f"{base_url}&page={page_num}"
        else:
            paginated_url = f"{base_url}?page={page_num}"
        pagination_urls.append(paginated_url)
    
    return pagination_urls

def extract_pagination_info(html):
    """
    Try to extract pagination info from the page to determine how many pages exist
    Enhanced to look for various pagination patterns
    """
    soup = BeautifulSoup(html, "html.parser")
    
    max_page = 1
    
    # Method 1: Look for pagination containers
    pagination_containers = [
        soup.find("div", class_="pagination"),
        soup.find("nav", class_="pagination"), 
        soup.find("ul", class_="pagination"),
        soup.find("div", class_="page-navigation"),
        soup.find("nav", class_="page-navigation")
    ]
    
    # Method 2: Look for page links
    page_links = list(soup.find_all("a", href=lambda x: x and "page=" in x))
    
    # Method 3: Look for "Next" or "Last" page indicators
    next_last_links = soup.find_all("a", string=lambda text: text and any(keyword in text.lower() for keyword in ["next", "last", "التالي", "الأخير", "آخر"]))
    
    # Process pagination containers
    for container in pagination_containers:
        if container:
            container_links = container.find_all("a", href=lambda x: x and "page=" in x)
            page_links.extend(container_links)
    
    # Extract page numbers from all found links
    for link in page_links:
        href = link.get("href", "")
        try:
            if "page=" in href:
                # Extract page number more robustly
                page_part = href.split("page=")[1].split("&")[0].split("#")[0]
                page_num = int(page_part)
                max_page = max(max_page, page_num)
        except (ValueError, IndexError):
            continue
    
    # Also check link text for page numbers
    for link in page_links:
        text = link.get_text(strip=True)
        try:
            if text.isdigit():
                page_num = int(text)
                max_page = max(max_page, page_num)
        except (ValueError, TypeError):
            continue
    
    # Check for "Last" page links that might contain the final page number
    for link in next_last_links:
        href = link.get("href", "")
        if "page=" in href:
            try:
                page_part = href.split("page=")[1].split("&")[0].split("#")[0]
                page_num = int(page_part)
                max_page = max(max_page, page_num)
            except (ValueError, IndexError):
                continue
    
    return max_page

def partition_article_content(article_element):
    if not ENABLE_ARTICLE_PARTITIONING:
        full_content = article_element.get_text(separator="\n", strip=True)
        return [clean_text(full_content)]
    
    chunks = []
    current_chunk = ""
    current_section_title = ""
    
    # Process each direct child element
    for element in article_element.find_all(recursive=False):
        element_text = ""
        element_type = element.name.lower() if element.name else "text"
        
        if element_type in ['h1', 'h2', 'h3', 'h4', 'h5', 'h6']:
            if current_chunk.strip() and len(current_chunk) >= MIN_CHUNK_SIZE:
                chunks.append(clean_text(current_chunk))
                current_chunk = ""
            
            current_section_title = element.get_text(strip=True)
            element_text = f"\n{current_section_title}\n"
            
        elif element_type == 'p':
            element_text = element.get_text(separator=" ", strip=True) + "\n\n"
            
        elif element_type in ['ul', 'ol']:
            # Lists - keep them together in sections
            list_items = []
            for li in element.find_all('li'):
                list_items.append(f"• {li.get_text(strip=True)}")
            element_text = "\n".join(list_items) + "\n\n"
            
        elif element_type == 'table':
            # Tables - extract as structured text
            table_text = []
            for row in element.find_all('tr'):
                cells = [cell.get_text(strip=True) for cell in row.find_all(['td', 'th'])]
                if cells:
                    table_text.append(" | ".join(cells))
            element_text = "\n".join(table_text) + "\n\n"
            
        elif element_type == 'blockquote':
            # Blockquotes
            element_text = f"\"({element.get_text(strip=True)})\"\n\n"
            
        else:
            # Other elements (div, span, etc.)
            element_text = element.get_text(separator=" ", strip=True) + "\n"
        
        # Add element text to current chunk
        potential_chunk = current_chunk + element_text
        
        if len(potential_chunk) > MAX_CHUNK_SIZE and current_chunk.strip():
            if len(current_chunk) >= MIN_CHUNK_SIZE:
                chunks.append(clean_text(current_chunk))
            
            if current_section_title:
                current_chunk = f"{current_section_title}\n{element_text}"
            else:
                # Add some overlap from previous chunk
                overlap_text = current_chunk[-CHUNK_OVERLAP:] if len(current_chunk) > CHUNK_OVERLAP else current_chunk
                current_chunk = overlap_text + element_text
        else:
            current_chunk = potential_chunk
    
    # Add the final chunk
    if current_chunk.strip() and len(current_chunk.strip()) >= MIN_CHUNK_SIZE:
        chunks.append(clean_text(current_chunk))
    elif current_chunk.strip():
        # If the final chunk is too small, append it to the previous chunk
        if chunks:
            chunks[-1] += "\n" + clean_text(current_chunk)
        else:
            chunks.append(clean_text(current_chunk))
    
    # Ensure we have at least one chunk
    if not chunks:
        full_content = article_element.get_text(separator="\n", strip=True)
        chunks = [clean_text(full_content)] if full_content.strip() else [""]
    
    return chunks

async def scrape_full_article_content(session, article_url):
    """
    Scrape and partition article content into meaningful sections
    """
    try:
        html = await fetch(session, article_url)
        if html is None:
            return []
            
        soup = BeautifulSoup(html, "html.parser")

        # Try both article-body and news-article-body classes
        article_content = (soup.find("article", class_="article-body") or 
                          soup.find("article", class_="news-article-body"))

        if article_content:
            # Remove unwanted elements
            for unwanted in article_content.select("script, style, aside, nav, header, footer, section, article, div.mce-toc"):
                unwanted.decompose()

            # Partition the content
            content_chunks = partition_article_content(article_content)
            return content_chunks
            
        else:
            return []  

    except Exception as e:
        print(f"Error scraping full article {article_url}: {e}")
        return []


async def scan_pagination_info(session):
    """
    Scan all start pages to determine total available pages before starting scraping
    """
    print("🔍 Scanning pagination information...")
    total_pages = 0
    page_info = {}
    
    for start_page in START_PAGES:
        try:
            print(f"  Checking: {start_page}")
            html = await fetch(session, start_page)
            if html is None:
                print(f"  ❌ Failed to fetch: {start_page}")
                page_info[start_page] = {"pages": 0, "error": "Failed to fetch"}
                continue
            
            max_pages_detected = extract_pagination_info(html)
            articles_on_first_page = len(extract_articles_from_listing_page(html, start_page))
            
            page_info[start_page] = {
                "pages": max_pages_detected,
                "articles_on_first_page": articles_on_first_page,
                "estimated_total_articles": max_pages_detected * articles_on_first_page
            }
            total_pages += max_pages_detected
            
            print(f"  ✅ {max_pages_detected} pages detected (~{articles_on_first_page} articles/page)")
            
        except Exception as e:
            print(f"  ❌ Error scanning {start_page}: {e}")
            page_info[start_page] = {"pages": 0, "error": str(e)}
    
    return total_pages, page_info

async def crawl():
    # Safety check: if the scraped articles file doesn't exist, reset visited URLs
    if not os.path.exists(OUTPUT_FILE) and os.path.exists(VISITED_URLS_FILE):
        print("⚠️ Scraped articles file not found but visited URLs exist")
        print("🔄 This indicates the data file was accidentally deleted")
        print("📋 Automatically resetting visited URLs to start fresh...")
        os.remove(VISITED_URLS_FILE)
        print("✅ Visited URLs reset - will start scraping from the beginning")
    
    async with aiohttp.ClientSession(
        headers={"User-Agent": "AltibbiScraper/1.0 (+contact)"}
    ) as session:
        
        visited_urls = load_visited_urls()
        print(f"Loaded {len(visited_urls)} previously visited URLs")
        
        # Scan pagination info upfront
        total_pages, page_info = await scan_pagination_info(session)
        
        print("\n" + "="*60)
        print("📊 PAGINATION SCAN RESULTS:")
        print("="*60)
        
        total_estimated_articles = 0
        for start_page, info in page_info.items():
            if "error" in info:
                print(f"❌ {start_page}: {info['error']}")
            else:
                estimated = info.get('estimated_total_articles', 0)
                total_estimated_articles += estimated
                print(f"✅ {start_page}:")
                print(f"   📄 Pages: {info['pages']}")
                print(f"   📰 Articles per page: ~{info['articles_on_first_page']}")
                print(f"   📈 Estimated total articles: ~{estimated}")
        
        print(f"\n🎯 TOTAL ESTIMATED ARTICLES ACROSS ALL SECTIONS: ~{total_estimated_articles}")
        print(f"📑 TOTAL PAGES TO SCRAPE: {total_pages}")
        
        if MAX_ARTICLES is None:
            print(f"🚀 Running in UNLIMITED mode - will attempt to scrape all ~{total_estimated_articles} articles")
        else:
            print(f"🎯 Running with limit of {MAX_ARTICLES} articles (out of ~{total_estimated_articles} available)")
            if MAX_ARTICLES > total_estimated_articles:
                print(f"⚠️ Your limit ({MAX_ARTICLES}) is higher than estimated available articles (~{total_estimated_articles})")
        
        print("="*60 + "\n")
        
        # Small delay before starting actual scraping
        await asyncio.sleep(2)
        
        articles_processed = 0
        batch_size = 10  # parallel scraping
        
        os.makedirs("data", exist_ok=True)
        
        async with aiofiles.open(OUTPUT_FILE, "a", encoding="utf-8") as f:
            for start_page in START_PAGES:
                if MAX_ARTICLES is not None and articles_processed >= MAX_ARTICLES:
                    print(f"Reached maximum articles limit ({MAX_ARTICLES})")
                    break
                    
                try:
                    print(f"Scraping main page: {start_page}")
                    
                    html = await fetch(session, start_page)
                    if html is None:
                        print(f"Failed to fetch main page: {start_page}")
                        continue
                        
                    articles = extract_articles_from_listing_page(html, start_page)
                    
                    new_articles = [art for art in articles if art["url"] not in visited_urls]
                    print(f"Found {len(articles)} articles, {len(new_articles)} new")
                    
                    processed_count = await process_articles_in_batches(session, f, new_articles, visited_urls, articles_processed, batch_size, MAX_ARTICLES)
                    articles_processed += processed_count
                    
                    if MAX_ARTICLES is not None and articles_processed >= MAX_ARTICLES:
                        print(f"Reached maximum articles limit ({MAX_ARTICLES})")
                        break
                    
                    max_pages_detected = extract_pagination_info(html)
                    print(f"Detected {max_pages_detected} pages for {start_page}")
                    
                    pagination_urls = generate_pagination_urls(start_page, max_pages_detected)
                    
                    for page_url in pagination_urls[1:]:
                        if MAX_ARTICLES is not None and articles_processed >= MAX_ARTICLES:
                            print(f"Reached maximum articles limit ({MAX_ARTICLES})")
                            break
                            
                        try:
                            print(f"Scraping page: {page_url}")
                            page_html = await fetch(session, page_url)
                            if page_html is None:
                                print(f"Failed to fetch page: {page_url}")
                                continue
                                
                            page_articles = extract_articles_from_listing_page(page_html, page_url)
                            
                            if not page_articles:
                                print(f"No articles found on {page_url}, stopping pagination")
                                break
                            
                            new_page_articles = [art for art in page_articles if art["url"] not in visited_urls]
                            print(f"Found {len(page_articles)} articles, {len(new_page_articles)} new on this page")
                            
                            if MAX_ARTICLES is not None:
                                remaining_slots = MAX_ARTICLES - articles_processed
                                if len(new_page_articles) > remaining_slots:
                                    new_page_articles = new_page_articles[:remaining_slots]
                                    print(f"Trimmed to {len(new_page_articles)} articles to stay within limit")
                            
                            processed_count = await process_articles_in_batches(session, f, new_page_articles, visited_urls, articles_processed, batch_size, MAX_ARTICLES)
                            articles_processed += processed_count
                            
                            if MAX_ARTICLES is not None and articles_processed >= MAX_ARTICLES:
                                print(f"Reached maximum articles limit ({MAX_ARTICLES})")
                                break
                            
                        except Exception as e:
                            print(f"Error processing pagination page {page_url}: {e}")
                            continue
                        
                except Exception as e:
                    print(f"Error processing {start_page}: {e}")
    
    if MAX_ARTICLES is None:
        print(f"Done! Processed {articles_processed} articles total (UNLIMITED mode). Output saved to {OUTPUT_FILE}")
    else:
        print(f"Done! Processed {articles_processed} articles total. Output saved to {OUTPUT_FILE}")
    print(f"Checkpoint saved to {VISITED_URLS_FILE} with {len(visited_urls)} URLs")

async def process_articles_in_batches(session, f, articles, visited_urls, offset, batch_size, max_limit):
    """Process articles in batches with parallel content scraping"""
    articles_processed_in_batch = 0
    
    for i in range(0, len(articles), batch_size):
        batch = articles[i:i+batch_size]
        
        # Trim batch if it would exceed the global limit (only if limit is set)
        if max_limit is not None:
            remaining_slots = max_limit - (offset + articles_processed_in_batch)
            if len(batch) > remaining_slots:
                batch = batch[:remaining_slots]
                
        if not batch:  # No more articles to process
            break
            
        print(f"Processing batch {i//batch_size + 1}: {len(batch)} articles")
        
        # Parallel scraping of partitioned content for the batch
        tasks = [scrape_full_article_content(session, article["url"]) for article in batch]
        content_chunks_list = await asyncio.gather(*tasks, return_exceptions=True)
        
        for j, (article, content_chunks) in enumerate(zip(batch, content_chunks_list)):
            try:
                if isinstance(content_chunks, Exception):
                    print(f"Error scraping {article['title']}: {content_chunks}")
                    content_chunks = []
                
                # Create base article data - use article_id if available, fallback to hash
                article_id = article.get("article_id", "").strip()
                if article_id:
                    base_article_id = article_id
                else:
                    # Fallback to hash if no article_id available
                    base_article_id = hashlib.sha1(article["url"].encode()).hexdigest()
                
                if content_chunks:
                    # Save each chunk as a separate JSON record
                    for chunk_index, chunk_content in enumerate(content_chunks):
                        if chunk_content.strip():  # Only save non-empty chunks
                            chunk_data = {
                                "id": f"{base_article_id}_chunk_{chunk_index}",  # Unique ID for each chunk
                                "original_article_id": base_article_id,  # Reference to original article
                                "title": article["title"],
                                "category": article["category"],
                                "content": chunk_content,  # The actual chunk content
                                "chunk_index": chunk_index,
                                "total_chunks": len(content_chunks),
                                "url": article["url"],
                                "article_id": article.get("article_id", "")
                            }
                            await save_article(f, chunk_data, visited_urls)
                else:
                    # Fallback: if no chunks, save empty record
                    fallback_data = {
                        "id": base_article_id,
                        "original_article_id": base_article_id,
                        "title": article["title"],
                        "category": article["category"],
                        "content": "",
                        "chunk_index": 0,
                        "total_chunks": 0,
                        "url": article["url"],
                        "article_id": article.get("article_id", "")
                    }
                    await save_article(f, fallback_data, visited_urls)
                articles_processed_in_batch += 1
                
                current_count = offset + articles_processed_in_batch
                print(f"[{current_count}] Saved: {article['title'][:50]}...")
                
                if max_limit is not None and current_count >= max_limit:
                    print(f"Reached maximum articles limit ({max_limit})")
                    return articles_processed_in_batch
                    
            except Exception as e:
                print(f"Error processing article {article.get('title', 'Unknown')}: {e}")
        
        await asyncio.sleep(0.5)
    
    return articles_processed_in_batch

if __name__ == "__main__":
    asyncio.run(crawl())