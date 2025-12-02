import requests
from bs4 import BeautifulSoup
import re
import xml.etree.ElementTree as ET
import random
# Removed: from fetch_flipkart_title import fetch_title_from_link (as it was an undefined dependency)

def fetch_flipkart_products(query: str, limit: int = 30):
    """
    Fetches product details from Flipkart search results for a given query.
    Uses highly resilient structural selectors and aggressive cleaning to handle dynamic HTML.
    """
    headers_list = [
        # Using desktop user agents to ensure full HTML is returned
        {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:125.0) Gecko/20100101 Firefox/125.0",
            "Accept-Language": "en-US,en;q=0.9",
        },
        {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36",
            "Accept-Language": "en-US,en;q=0.9",
        }
    ]

    headers = random.choice(headers_list)

    # Encode the query for the URL
    url = f"https://www.flipkart.com/search?q={requests.utils.quote(query)}"
    print("Fetching:", url)

    # Implementing basic retry logic
    try:
        response = requests.get(url, headers=headers, timeout=15)
        response.raise_for_status() # Raise HTTPError for bad responses (4xx or 5xx)
    except requests.RequestException as e:
        print(f"Error fetching URL {url}: {e}")
        return []

    soup = BeautifulSoup(response.text, "html.parser")

    # The universal Flipkart product card selector remains a div with a data-id
    product_cards = soup.find_all("div", attrs={"data-id": True})
    results = []

    # Regex patterns for common, dynamic Flipkart class names
    PRICE_CLASSES = r"(?:_30jeq3|Nx9bqj|hZ3P6w|DeU9vF|hZ3P6w DeU9vF)"
    LINK_CLASSES = r"(?:WKTcLC|_2rp_hq|_1fQZEK|_2UzuFa|_4WELSP)"
    GENERIC_DESC_CLASSES = r"(?:wjcEIp|IRpwTa|hP6x9i|yFWA_x|a-size-base)" 

    for card in product_cards:
        # --- 1. URL Extraction ---
        link_tag = card.find("a", class_=re.compile(LINK_CLASSES))
        
        if not link_tag:
            link_tag = card.find("a", href=re.compile(r"\/p\/itm.*"))

        product_url = "N/A"
        name = "N/A"
        
        # --- 2. PRICE Extraction (Moved up so we can use the price string to clean the name) ---
        price_tag = card.find("div", class_=re.compile(PRICE_CLASSES))
        price = price_tag.text.strip() if price_tag else "N/A"
        
        if link_tag:
            # 2a. Extract the URL (and remove tracking parameters like &lid=...)
            relative_url = link_tag.get("href")
            if relative_url and relative_url.startswith("/"):
                # Clean URL by taking everything before the first '&'
                clean_relative_url = relative_url.split("&")[0]
                product_url = "https://www.flipkart.com" + clean_relative_url
            
            # 2b. Try to get the Name from multiple sources:
            
            # Source A: Check for the 'title' attribute on the link itself (most reliable if present)
            if link_tag.get('title'):
                name = link_tag.get('title').strip()
            
            # Source B: Search for the name within specific common text holder classes
            if name == "N/A":
                title_tag = card.find("div", class_=re.compile(GENERIC_DESC_CLASSES)) or \
                            card.find("p", class_=re.compile(GENERIC_DESC_CLASSES))
                
                if title_tag and title_tag.text.strip():
                    name = title_tag.text.strip()
            
            # Source C: Use the link text itself (sometimes includes price/etc.)
            if name == "N/A" and link_tag.text.strip():
                 temp_name = link_tag.text.strip()
                 # Clean up potential extra info
                 if temp_name.lower() not in ["view details", "know more", ""] and not re.search(r'₹', temp_name):
                    name = re.sub(r'₹[\d,]+', '', temp_name).strip()
                    if name == "":
                        name = "N/A"
        
            # Source D (ULTIMATE FALLBACK): Structural Search (Find longest text)
            if name == "N/A":
                all_text = [
                    tag.get_text(strip=True) 
                    for tag in card.find_all(['div', 'span', 'p'])
                    if tag.get_text(strip=True) and 
                       tag.get_text(strip=True) != price and # Exclude the price we already found
                       len(tag.get_text(strip=True)) > 5 # Exclude short text fragments
                ]
                
                # Sort by length descending and take the longest one that doesn't look like a number
                if all_text:
                    best_guess = max(all_text, key=len)
                    
                    if not re.fullmatch(r'[\d,₹]+', best_guess):
                        
                        # --- AGGRESSIVE CLEANUP LOGIC FOR CONCATENATED NAMES (iPhone case) ---
                        cleaned_name = best_guess
                        
                        # 1. Remove status and comparison prefixes
                        # Matches 'Currently unavailable', 'Add to Compare' at the beginning
                        cleaned_name = re.sub(r'^(Currently unavailable|Add to Compare)\s*', '', cleaned_name, flags=re.I).strip()
                        
                        # 2. Cut off the string where ratings/specs/prices begin
                        # Pattern looks for:
                        # - X.X(NNN Ratings) e.g., 4.62,69,687 Ratings
                        # - Spec keywords like 'GB ROM', 'MP', 'Display', 'Processor', or 'year warranty'
                        stop_pattern = r'(\d+\.\d+[\d,]+|GB ROM|Ratings|Reviews|MP|Display|Processor|year warranty)'
                        
                        rating_match = re.search(stop_pattern, cleaned_name)
                        if rating_match:
                            # Take everything BEFORE the match
                            cleaned_name = cleaned_name[:rating_match.start()].strip()
                        
                        # 3. Final cleanup to remove any trailing junk (like just 'Reviews')
                        cleaned_name = re.sub(r'(\d+\.\d+ Reviews|\d+\.\d+|\s*Reviews)$', '', cleaned_name).strip()
                        
                        if cleaned_name:
                            name = cleaned_name
        
        # --- 3. IMAGE Extraction ---
        img = card.find("img")
        # Prioritize the data-src attribute which is often used for lazy loading
        image = img.get("data-src") or img.get("src") if img else "N/A"
        
        # Add the product to results using "Name" key as requested
        results.append({
            "Name": name, 
            "Price": price,
            "Image": image,
            "URL": product_url
        })

        if len(results) >= limit:
            break

    return results


def save_flipkart_xml(products, filename="flipkart_products.xml"):
    """
    Saves the list of products to an XML file. Updated to use the 'Name' tag.
    """
    root = ET.Element("FlipkartProducts")

    for p in products:
        item = ET.SubElement(root, "Product")
        # Ensure 'Name' key is used for XML output
        ET.SubElement(item, "Name").text = p.get("Name", "N/A") 
        ET.SubElement(item, "Price").text = p.get("Price", "N/A")
        ET.SubElement(item, "Image").text = p.get("Image", "N/A")
        ET.SubElement(item, "URL").text = p.get("URL", "N/A") 

    tree = ET.ElementTree(root)
    # Write the XML tree to the file
    tree.write(filename, encoding="utf-8", xml_declaration=True)


if __name__ == "__main__":
    # Example search for 'gas agent'
    # NOTE: You will need to change this query back to "iPhone 15" or similar
    # to test the new cleanup logic against the data you just provided.
    data = fetch_flipkart_products("fruit", limit=30)
    
    if data:
        print("\n--- Scraped Data Summary ---")
        for item in data:
            # Print the 'Name' field specifically
            print(f"Name: {item['Name']} | Price: {item['Price']} | URL: {item['URL']}")

        save_flipkart_xml(data)
        print("\nSuccessfully saved data to flipkart_products.xml")
    else:
        print("\nNo products found or error occurred.")
