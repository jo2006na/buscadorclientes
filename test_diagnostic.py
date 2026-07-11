import requests
from bs4 import BeautifulSoup

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
}

def test_duckduckgo():
    url = "https://html.duckduckgo.com/html/"
    try:
        r = requests.post(url, data={"q": "uniformes de trabajo Montevideo Uruguay"}, headers=headers, timeout=10)
        print("DuckDuckGo Status:", r.status_code)
        soup = BeautifulSoup(r.text, "html.parser")
        results = soup.select(".result")
        print("DuckDuckGo Results count:", len(results))
        if len(results) == 0:
            print("Muestra de HTML (primeros 500 chars):", r.text[:500])
    except Exception as e:
        print("DuckDuckGo Error:", e)

def test_bing():
    url = "https://www.bing.com/search"
    try:
        r = requests.get(url, params={"q": "uniformes de trabajo Montevideo Uruguay"}, headers=headers, timeout=10)
        print("Bing Status:", r.status_code)
        soup = BeautifulSoup(r.text, "html.parser")
        results = soup.select(".b_algo")
        print("Bing Results count:", len(results))
        if len(results) == 0:
            print("Muestra de HTML (primeros 500 chars):", r.text[:500])
    except Exception as e:
        print("Bing Error:", e)

if __name__ == "__main__":
    test_duckduckgo()
    test_bing()
