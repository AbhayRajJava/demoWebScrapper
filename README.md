📄 Project Setup & Environment Guide
Flipkart + Amazon Product Scraper + LLM Matching API
1. System Requirements
Component	Requirement
OS	Windows / Linux / macOS
Python	3.10 or above
Internet	Required for scraping & API calls
2. Install Python & Required Tools & project from git hub:
Verify Python installation
python --version


or

python3 --version

Install pip
python -m ensurepip --default-pip
git clone https://github.com/AbhayRajJava/demoWebScrapper.git

3. Create Virtual Environment (Optional)
python -m venv venv

Activate Virtual Environment
🪟 Windows
venv\Scripts\activate

🐧 Linux / macOS
source venv/bin/activate

4. Install Dependencies

Create a requirements.txt file (or use below list to install manually)
pip install -r requirements.txt


Or manually:

pip install Flask flask-cors requests beautifulsoup4 lxml

5. Project File Structure
scraper-project/
│
├── amazon.py
├── flipkart.py
├── backend.py
├── model.py
├── insertToDb.py      (optional if DB used)
└── requirements.txt


Ensure all files are in same folder.

6. Setup Gemini Token -
-- 1. Go to the API keys page:
https://aistudio.google.com/app/apikey

-- 2. Click Create API Key

-- 3. Copy the key (looks like: AIzaSy...)

-- 4. Add your gemini api_key in .env-
API_KEY=your_api_key

--5. Also add your database info in the same .env file

7. Running the Backend API

In project directory:

python backend.py


If everything is correct, server starts on:

http://127.0.0.1:5000/match?product=laptop


Example request:

http://localhost:5000/match?product=iphone

8. Expected API Response

The API returns JSON:

[
  {
    "Name": "Laptop XYZ",
    "Price": "₹55,000",
    "Image": "link",
    "URL": "flipkart-link",
    "amazon": {
      "Name": "Laptop XYZ",
      "Price": "$620",
      "Image": "amazon-image-link",
      "match": "partial"
    }
  }
]

9. Common Troubleshooting
Issue	Reason	Fix
SSL or 503 response	Amazon/Flipkart blocking scraping	Wait, retry, change network
Parser returning empty list	HTML layout changed	Update selectors
Module not found	Missing dependency	Reinstall requirements
CORS error frontend	CORS disabled	Already enabled via flask_cors
10. Stop Server
CTRL + C

11. Notes / Best Practices

Do not run too many requests quickly (Amazon blocks)

Use VPN if IP is blocked

Use debug=False for production

🎉 You’re Ready to Run the Scraper

Now the environment is successfully setup to run:

python backend.py


Test with:

http://localhost:5000/match?product=air conditioner
