import requests
from bs4 import BeautifulSoup

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
}

def test_ddg_get():
    url = "https://html.duckduckgo.com/html/"
    try:
        r = requests.get(url, params={"q": "uniformes de trabajo Montevideo Uruguay"}, headers=headers, timeout=10)
        print("GET DDG Status:", r.status_code)
        soup = BeautifulSoup(r.text, "html.parser")
        results = soup.select(".result")
        print("GET DDG Results count:", len(results))
        if len(results) > 0:
            print("First result title:", soup.select_one(".result__a").get_text(strip=True))
    except Exception as e:
        print("GET DDG Error:", e)

def test_google_nodata():
    # Let's try to scrape normal google search with custom header
    url = "https://www.google.com/search"
    try:
        r = requests.get(url, params={"q": "uniformes de trabajo Montevideo Uruguay"}, headers=headers, timeout=10)
        print("Google Status:", r.status_code)
        soup = BeautifulSoup(r.text, "html.parser")
        # Google search results usually have h3 tags inside div.g
        results = soup.select("div.g")
        print("Google Results count:", len(results))
        if len(results) > 0:
            print("First google result title:", soup.select_one("div.g h3").get_text(strip=True))
    except Exception as e:
        print("Google Error:", e)

if __name__ == "__main__":
    test_ddg_get()
    test_google_nodata()
