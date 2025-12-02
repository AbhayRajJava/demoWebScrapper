from flask import Flask, request, jsonify
from amazon import fetch_first_amazon_product
from flipkart import fetch_flipkart_products, save_flipkart_xml
from model import create_llm_product_matching_query, get_llm_completion_with_backoff
from flask_cors import CORS
import json
import ast
import copy
from insertToDb import insert

app = Flask(__name__)
CORS(app)

@app.get("/match")
def run_function():
    product = request.args.get("product")
    print("Received query =", product)

    if not product:
        return jsonify({"error": "No product provided"}), 400

    # 1. Scrape data
    flipkart_data = fetch_flipkart_products(product, limit=30)
    save_flipkart_xml(flipkart_data)
    amazon_data = fetch_first_amazon_product(product)

    # 2. Create LLM prompt
    llm_query = create_llm_product_matching_query(flipkart_data, amazon_data)

    # 3. Call LLM
    llm_response = get_llm_completion_with_backoff(llm_query)

    if not llm_response:
        return jsonify({"error": "LLM failed"}), 500

    raw_text = llm_response
    print(raw_text)
    print("\n📌 RAW LLM OUTPUT:\n", raw_text)

    # 4. Attempt JSON decoding
    try:
        try:
            parsed = json.loads(raw_text)
        except json.JSONDecodeError:
            # Try safe eval if JSON is almost valid
            parsed = ast.literal_eval(raw_text)
        if not isinstance(parsed, list):
            raise ValueError("Parsed LLM output is not a list")
        
        try:
            insert(copy.deepcopy(parsed))
        except Exception as e:
            print("Insert to DB Failed ", e)
        parsed = jsonify(parsed)
        return parsed

    except Exception as e:
        print("❌ JSON parse error:", e)
        print("LLM returned:", raw_text)

        # Send SAFE fallback structure
        best_amazon_item = amazon_data[0] if isinstance(amazon_data, list) and amazon_data else {}

        return jsonify([
            {
                "Name": item.get("Title", "Unknown"),
                "Price": item.get("Price", "Unavailable"),
                "Image": item.get("Image", ""),
                "URL": item.get("Link", ""),

                "amazon": {
                    "Name": best_amazon_item.get("name", "Unknown"),
                    "Price": best_amazon_item.get("price", "Unavailable"),
                    "Image": best_amazon_item.get("image", ""),
                    "match": "unknown"
                }
            } for item in flipkart_data
        ])

if __name__ == "__main__":
    app.run(port=5000, debug=True)
