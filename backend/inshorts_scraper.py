import requests
from bs4 import BeautifulSoup
import json
import time
import unittest

BASE_HTML = "https://inshorts.com/en/read"
BASE_API = "https://inshorts.com/api/en/news"
HEADERS = {"User-Agent": "Mozilla/5.0", "X-Requested-With": "XMLHttpRequest"}

def parse_front_page(html):
    soup = BeautifulSoup(html, "html.parser")
    articles = []
    last_news_id = "nmdvdge4-1"

    for card in soup.find_all("div", itemtype="http://schema.org/NewsArticle"):
        title = card.find("span", itemprop="headline")
        author = card.find("span", class_="author")
        date = card.find("span", itemprop="datePublished")
        content = card.find("div", itemprop="articleBody")
        read_more = card.find("a", href=True )

        articles.append({
            "title": title.get_text(strip=True) if title else "",
            "author": author.get_text(strip=True) if author else "",
            "date": date["content"] if date and date.has_attr("content") else "",
            "content": content.get_text(strip=True) if content else "",
            "read_more_url": read_more["href"].strip() if read_more else ""
        })

        # # Get last news_id
        # meta_span = card.find("span", itemprop="mainEntityOfPage")
        # if meta_span and meta_span.has_attr("itemid"):
        #     news_url = meta_span["itemid"]
        #     last_news_id = news_url.split("-")[-1]

    return articles, last_news_id

def scrape_inshorts(category="top_stories", max_pages=5, page_limit=10):
    all_articles = []

    r = requests.get(BASE_HTML, headers=HEADERS, timeout=10)
    r.raise_for_status()
    articles, news_offset = parse_front_page(r.text)
    all_articles.extend(articles)

    for page in range(max_pages):
        if not news_offset:
            break

        params = {
            "category": category,
            "max_limit": page_limit,
            "include_card_data": "true",
            "news_offset": news_offset
        }

        r = requests.get(BASE_API, headers=HEADERS, params=params, timeout=10)
        r.raise_for_status()
        data = r.json()
        # print("datas" , data)

        # cards = data.get("data", {}).get("cards", [])
        cards = data.get("data", {}).get("news_list", [])
        if not cards:
            break

        for card in cards:
            all_articles.append({
                "title": card.get("news_obj", "").get("title" , ""),
                "author": card.get("news_obj", "").get("author_name" , ""),
                "date": card.get("news_obj", "").get("position_expire_time" , ""),
                "content": card.get("news_obj", "").get("content" , ""),
                "read_more_url": card.get("news_obj", "").get("source_url" , "")
            })

        news_offset = data.get("data", {}).get("last_news_id")
        print(f"Page {page+1}: Fetched {len(cards)} articles, next offset={news_offset}")
        time.sleep(1)

    return all_articles

# -------------------------
# Unit Test
# -------------------------
class TestInshortsScraper(unittest.TestCase):
    def test_parse_sample(self):
        sample_html = """
        <div class="news-card">
            <span itemprop="headline">Test Title</span>
            <div itemprop="articleBody">This is a test article content.</div>
            <span class="author">John Doe</span>
            <span class="date">18 Sep 2025</span>
            <a class="source" href="http://example.com">Read More</a>
        </div>
        """
        soup = BeautifulSoup(sample_html, "html.parser")
        card = soup.find("div", class_="news-card")

        title = card.find("span", itemprop="headline").text.strip()
        self.assertEqual(title, "Test Title")
        content = card.find("div", itemprop="articleBody").text.strip()
        self.assertIn("test article", content)

if __name__ == "__main__":
    articles = scrape_inshorts(max_pages=10, page_limit=20)
    print(f"✅ Total articles scraped: {len(articles)}")
    with open("inshorts_read.json", "w", encoding="utf-8") as f:
        json.dump(articles, f, indent=2, ensure_ascii=False)
    print("Saved to inshorts_read.json")
