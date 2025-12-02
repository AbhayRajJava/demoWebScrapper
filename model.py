import os
from openai import OpenAI
import json
import time
from flipkart import fetch_flipkart_products, save_flipkart_xml
from amazon import fetch_first_amazon_product
from google import genai
import re

def clean_json(raw):
    return re.sub(r"```json|```", "", raw).strip()

def create_llm_product_matching_query(flipkart_data, amazon_data):
    """
    Constructs the prompt for the LLM to perform product matching.
    """
    # Use json.dumps to reliably serialize the data for the LLM
    flipkart_json = json.dumps(flipkart_data, indent=2)
    amazon_json = json.dumps(amazon_data, indent=2)

    query = query = f"""
            Give pairs of matching products from two sites with their price and image link in JSON form.
            Leave second empty if no match is found. Match exact products — company name,
            product name, and other features should be the same. Do not use any python script.
            Return ONLY JSON — no text, no explanation, not even a single word. Accuracy must be high.
            Also mark it --> convert dollar to rupees for all prices.
            Return all matches in the same format. Do not use ....
            Send max 30 matches, not more, also do not send the stripped output.
            Keep this format exactly:

            [{{
                "Name": "Thomson 7.5 kg 5 Star Aqua Magic Semi Automatic Top Load Washing Machine Black",
                "Price": "₹7,690",
                "Image": "https://rukminim2.flixcart.com/image/312/312/xif0q/washing-machine-new/b/x/b/-original-imah3zyxzxqeszja.jpeg?q=70",
                "URL": "https://www.flipkart.com/thomson-7-5-kg-5-star-aqua-magic-semi-automatic-top-load-washing-machine-black/p/itme8d187d783edc?pid=WMNGR5WSESZZXFA4",
                "amazon": {{
                    "Name": "Whirlpool 7.0 Kg 5 Star MAGIC CLEAN Semi-Automatic Top Loading Washing Machine (MAGIC CLEAN RYL SRS 7.0 GREY DAZZLE (5YR), 4 Year Comprehensive Warranty, 1400 RPM Motor, 5 Year Motor Warranty)",
                    "Price": "$106.12",
                    "Image": "https://m.media-amazon.com/images/I/61Juxcx33PL._AC_UY218_.jpg",
                    "match": "partial"
                }}
            }} ]

            Do NOT change the above format.

            FLIPKART DATA (INR):
            {flipkart_json}

            AMAZON DATA (USD/Other Currency):
            {amazon_json}
            """

    return query

def get_llm_completion_with_backoff(query, max_retries=3):
    """Handles LLM call with exponential backoff."""
    for attempt in range(max_retries):
        try:
            print(f"Sending matching query to LLM (Attempt {attempt + 1})...")
            client = genai.Client(api_key=os.getenv("API_KEY"))
            completion = client.models.generate_content(
                model="gemini-2.0-flash-lite",
                contents=query,
            )

            print(completion.text)
            return clean_json(completion.text)
        except Exception as e:
            if attempt < max_retries - 1:
                delay = 2 ** attempt
                print(f"API Error: {e}. Retrying in {delay} seconds...")
                time.sleep(delay)
            else:
                print(f"API Error: {e}. Max retries reached.")
                return None

if __name__ == "__main__":
    product = input("Enter product name: ")
    
    # 1. Fetch data
    data = fetch_flipkart_products(product, limit=30)
    save_flipkart_xml(data) # Assuming this function exists elsewhere
    result = fetch_first_amazon_product(product) # Renamed to 'result' for consistency with snippet
    
    print("Data = ", data)
    print("Result = ", result)
    print("Executed Successfully!")
    
    # 2. Prepare query for the LLM
    llm_query = create_llm_product_matching_query(data, result)
    
    # 3. Call the LLM to get product matches
    llm_response_message = get_llm_completion_with_backoff(llm_query)
    
    # 4. Print the LLM's structured output
    if llm_response_message:
        print("\n--- LLM Product Matching Result ---")
        print("Model: meta-llama/Llama-3.1-8B-Instruct")
        print(llm_response_message)
        print("---------------------------------")
    else:
        print("\nFailed to get a response from the LLM after multiple attempts.")