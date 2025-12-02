import os
import requests
from bs4 import BeautifulSoup
import urllib.parse
import random
import time
import xml.etree.ElementTree as ET

HF_API_TOKEN = None
HF_MODEL = "sentence-transformers/all-MiniLM-L6-v2"

def hf_similarity(text1: str, text2: str) -> float:
    return 0.0


def save_to_xml(filename, products):
    root = ET.Element("AmazonProducts")

    for item in products:
        product_el = ET.SubElement(root, "Product")
        for key, value in item.items():
            child = ET.SubElement(product_el, key)
            child.text = str(value)

    tree = ET.ElementTree(root)
    tree.write(filename, encoding="utf-8", xml_declaration=True)


def fetch_first_amazon_product(query: str):

    session = requests.Session()
    headers_list = [
        {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:122.0) Gecko/20100101 Firefox/122.0",
            "Accept-Language": "en-IN,en;q=0.9",
            "Accept-Encoding": "gzip, deflate, br",
            "Referer": "https://www.amazon.in/",
        },
        {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                          "(KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
            "Accept-Language": "en-IN,en;q=0.9",
            "Accept-Encoding": "gzip, deflate, br",
            "Referer": "https://www.amazon.in/",
        }
    ]

    q = urllib.parse.quote_plus(query)
    url = f"https://www.amazon.in/s?k={q}"
    print(f"🔍 Fetching: {url}")

    response = None
    for attempt in range(3):
        headers = random.choice(headers_list)
        try:
            response = session.get(url, headers=headers, timeout=12)
            if response.status_code in [500, 503]:
                print(f"⚠️ Amazon returned {response.status_code} (attempt {attempt+1}) — retrying...")
                time.sleep(random.uniform(2, 5))
                continue
            response.raise_for_status()
            break
        except Exception as e:
            print(f"⚠️ Attempt {attempt+1} failed: {e}")
            time.sleep(random.uniform(2, 5))
    else:
        print("❌ All attempts failed — Amazon blocked the request.")
        fail_data = [{"Amazon_Title": "Fetch Failed", "Amazon_Price": "N/A", "Amazon_Image": "N/A"}]
        save_to_xml(f"amazon_{query.replace(' ', '_')}.xml", fail_data)
        return fail_data

    soup = BeautifulSoup(response.text, "html.parser")
    product_divs = soup.find_all("div", {"data-component-type": "s-search-result"})

    if not product_divs:
        print("❌ No products found in HTML.")
        fail_data = [{"Amazon_Title": "Not Found", "Amazon_Price": "N/A", "Amazon_Image": "N/A"}]
        save_to_xml(f"amazon_{query.replace(' ', '_')}.xml", fail_data)
        return fail_data

    collected_products = []

    for div in product_divs[:30]:  # <-- FETCH TOP 30 PRODUCTS
        title_tag = (
            div.find("span", {"class": "a-size-medium a-color-base a-text-normal"})
            or div.find("span", {"class": "a-size-base-plus a-color-base a-text-normal"})
            or div.find("span", {"class": "a-size-base a-color-base a-text-normal"})
            or div.find("h2")
        )
        price_tag = div.find("span", {"class": "a-price-whole"})
        img_tag = div.find("img")

        if not title_tag:
            continue

        title = title_tag.text.strip()
        price = price_tag.text.strip().replace(",", "") if price_tag else "N/A"

        if price != "N/A":
            try:
                price_usd = round(float(price) / 80, 2)
                price = f"${price_usd}"
            except:
                price = "N/A"

        image = img_tag["src"] if img_tag and img_tag.get("src") else "N/A"

        similarity = hf_similarity(query, title)

        collected_products.append({
            "Amazon_Title": title,
            "Amazon_Price": price,
            "Amazon_Image": image,
            "Similarity_to_Query": similarity
        })

    filename = f"amazon_{query.replace(' ', '_')}.xml"
    save_to_xml(filename, collected_products)

    return collected_products

if __name__ == "__main__":
    result = fetch_first_amazon_product("laptop")
    print(result)

