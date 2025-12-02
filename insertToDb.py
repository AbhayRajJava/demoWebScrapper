import os
from pymongo import MongoClient
import json
from dotenv import load_dotenv

# Load variables from .env
load_dotenv()

MONGO_URI = os.getenv("MONGO_URI")
DB_NAME = os.getenv("DB_NAME")
COLLECTION_NAME = os.getenv("COLLECTION_NAME")

def insert(example_model_output):
    client = MongoClient(MONGO_URI)
    db = client[DB_NAME]
    collection = db[COLLECTION_NAME]

    try:
        if example_model_output:
            # Convert JSON string to Python object if needed
            if isinstance(example_model_output, str):
                example_model_output = json.loads(example_model_output)

            if isinstance(example_model_output, list):
                # Insert list of documents
                collection.insert_many(example_model_output)
                print(f"✅ Successfully inserted {len(example_model_output)} documents.")

            elif isinstance(example_model_output, dict):
                # Insert single document
                collection.insert_one(example_model_output)
                print("✅ Successfully inserted 1 document.")

            else:
                print("⚠️ Unsupported data type:", type(example_model_output))
        else:
            print("⚠️ No data to insert.")

    except Exception as e:
        print("❌ Error inserting into MongoDB:", e)

    # Show first few records
    for doc in collection.find().limit(5):
        print(doc)
