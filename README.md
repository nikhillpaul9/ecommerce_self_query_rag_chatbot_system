# **🛒 RetailRAG: End-to-End E-Commerce TV Assistant**

An advanced, end-to-end Retrieval-Augmented Generation (RAG) pipeline and chatbot designed for e-commerce. This project dynamically scrapes television data from Amazon, structures it using strict Pydantic schemas, indexes it into a Pinecone vector database, and uses LangChain's **Self-Querying Retriever** to provide highly accurate, memory-aware product recommendations.

## **✨ Key Features**

* **Robust Web Scraping:** Uses Selenium with stealth configurations to bypass basic bot-detection, extracting prices, exact technical specs, coupons, and high-res dynamic image URLs from Amazon.  
* **Strict Data Contracts:** Utilizes Pydantic V2 to enforce data types (e.g., ensuring prices are floats) before pushing to the vector database.  
* **Self-Querying RAG:** Leverages LangChain's SelfQueryRetriever (backed by GPT-4o-mini) to translate natural language (e.g., *"Find TVs under 50k"*) into strict Pinecone metadata filters, avoiding hallucinated recommendations.  
* **Conversational Memory:** Maintains context across multi-turn chats.  
* **Interactive UI:** A modular Streamlit frontend that renders chat history, AI responses, and rich product cards containing images, pricing, and direct purchase links.

## **🏗️ Architecture & File Structure**

The project is heavily modularized to separate data ingestion, schema validation, vector storage, AI orchestration, and the frontend UI.

📦 project-root  
 ┣ 📜 amazon\_product\_links.csv  \# Input file containing Brands and Amazon URLs to scrape  
 ┣ 📜 scraped\_tvs.json          \# Auto-generated JSON output from the scraper  
 ┣ 📜 scraper.py                \# Selenium-based Amazon web scraper  
 ┣ 📜 schema.py                 \# Pydantic data models & LangChain Document serialization  
 ┣ 📜 database.py               \# Pinecone initialization, upserting, and deletion logic  
 ┣ 📜 retriver.py               \# Core LangChain RAG pipeline & conversational memory  
 ┣ 📜 main.py                   \# Orchestrator (seeds database & exposes pipeline)  
 ┣ 📜 app.py                    \# Modular Streamlit frontend application  
 ┣ 📜 .env                      \# Environment variables (API Keys)  
 ┗ 📜 README.md                 \# Project documentation

### **🧩 Module Deep Dive**

* **scraper.py**: Reads amazon\_product\_links.csv, spins up a stealth Chrome WebDriver, and scrapes the DOM. Extracts deep nested JSON for high-res images and cleans pricing strings into floats.  
* **schema.py**: Defines TVProductModel. Contains the critical to\_langchain\_document() method which splits semantic text (for dense vector search) from exact numbers/categories (for metadata filtering).  
* **database.py**: Manages the PineconeVectorStore. Includes methods to wipe the index and upsert new batches of LangChain Document objects.  
* **retriver.py**: The AI brain. Builds a create\_history\_aware\_retriever combined with a SelfQueryRetriever. Custom PromptTemplate injections ensure the LLM sees exact metadata (prices, links) for grounded answers.  
* **app.py**: The Streamlit interface. Handles session IDs, renders UI layout, and parses the retrieved LangChain source documents to display visual product cards.

## **☁️ GCP Deployment (Cloud Run)**

The chatbot is containerized and ready to be deployed to Google Cloud Run for a scalable, serverless, public-facing URL.

### **1\. Install Google Cloud SDK (Windows)**

Download and run the [Google Cloud CLI installer for Windows](https://cloud.google.com/sdk/docs/install#windows).

Once installed, open your Command Prompt or PowerShell and initialize it:

gcloud auth login  
gcloud config set project YOUR\_GCP\_PROJECT\_ID

### **2\. Deploy to Cloud Run**

Run the following command from the root of your project directory. This will automatically build the container and deploy the app.

*(Make sure to replace the placeholder keys with your actual API keys so the cloud environment can access them. This command is formatted as a single line to run perfectly in Windows CMD or PowerShell).*

gcloud run deploy retailrag-chatbot \--source . \--port 8080 \--allow-unauthenticated \--set-env-vars="OPENAI\_API\_KEY=sk-your-openai-api-key,PINECONE\_API\_KEY=your-pinecone-api-key"

### **3\. Access your App**

Once the deployment finishes (usually takes 2-3 minutes), GCP will provide a public URL in the terminal (e.g., https://retailrag-chatbot-xyz.a.run.app). Click the link to use your chatbot live on the web\!

*(Note: The Selenium web scraper should still be run locally to update the Pinecone vector database. The Cloud Run app simply retrieves that data.)*

## **🚀 Installation & Setup**

### **1\. Prerequisites**

Ensure you have Python 3.9+ and Google Chrome installed on your machine.

### **2\. Install Dependencies**

Run the following command to install all required libraries:

pip install langchain langchain-core langchain-community langchain-openai langchain-pinecone pinecone lark python-dotenv pydantic beautifulsoup4 selenium webdriver-manager streamlit

*(Note: lark is strictly required for LangChain's SelfQuery parsing).*

### **3\. Environment Variables**

Create a .env file in the root directory and add your API keys:

OPENAI\_API\_KEY=sk-your-openai-api-key  
PINECONE\_API\_KEY=your-pinecone-api-key

## **🛠️ Usage Guide**

### **Step 1: Scrape the Latest Data**

Populate amazon\_product\_links.csv with the URLs you wish to index. Run the scraper:

python scraper.py

*This will open an automated Chrome window. If Amazon requests a CAPTCHA, solve it manually in the window, and the script will continue automatically. The data will be saved to scraped\_tvs.json.*

### **Step 2: Seed the Vector Database (Pinecone)**

To wipe the existing vector index and inject your newly scraped data, temporarily uncomment the seed\_database(pinecone\_manager) line inside the main.py file, then run:

python main.py

*Once seeded, you can comment that line back out to prevent re-uploading data on every run.*

### **Step 3: Launch the Chat UI**

Start the Streamlit web application:

streamlit run app.py

## **🧠 Example Queries**

Try asking the bot complex, multi-constraint queries:

* *"I need a 55-inch LG OLED TV with a 120Hz refresh rate for gaming."*  
* *"Show me 4K TVs under ₹50,000."*  
* *"Do any of those have coupon discounts available?"* (Testing conversational memory)

## **🛡️ License & Disclaimer**

This project is for educational and portfolio purposes. Web scraping Amazon is subject to their Terms of Service. Always scrape responsibly and consider using official APIs or proxies for commercial-scale production.