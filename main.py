import os
import json
from dotenv import load_dotenv
from schema import TVProductModel, TVSpecification
from database import PineconeManager
from retrieval import LangchainTVAssistant

def seed_database(pinecone_manager: PineconeManager):
    """Seeds the catalog with scraped data to verify downstream performance workflows."""
    print("Preparing scraped data for Pinecone ingestion...")
    
    if not os.path.exists("scraped_tvs.json"):
        print("Warning: 'scraped_tvs.json' not found. Please run scraper.py first.")
        return

    with open("scraped_tvs.json", "r", encoding="utf-8") as f:
        data = json.load(f)

    # Convert raw JSON dicts into Pydantic models, then to Langchain Document objects
    docs = []
    for item in data:
        try:
            tv_model = TVProductModel(**item)
            docs.append(tv_model.to_langchain_document())
        except Exception as e:
            print(f"Skipping product due to schema error: {e}")
    
    if not docs:
        print("No valid documents found to upsert.")
        return

    # --- NEW: Delete all existing records before upserting ---
    pinecone_manager.delete_all_documents()

    # Upsert new data into Pinecone
    pinecone_manager.upsert_documents(docs)
    print(f"Database seeding complete! Upserted {len(docs)} TVs.")

# Add this function somewhere in your main.py file
def setup_pipeline():
    """Exposes the initialized pipeline for external frontends like Streamlit."""
    from dotenv import load_dotenv
    load_dotenv()
    pinecone_manager = PineconeManager(index_name="amazon-tv-catalog")
    return LangchainTVAssistant(pinecone_manager)

def main():
    # Load environment variables from the .env file
    load_dotenv()

    # Setup your environment variables first
    
    if not os.getenv("OPENAI_API_KEY") or not os.getenv("PINECONE_API_KEY"):
        raise EnvironmentError("Please set OPENAI_API_KEY and PINECONE_API_KEY environment variables.")

    # 1. Initialize Pinecone Vector Database
    pinecone_manager = PineconeManager(index_name="amazon-tv-catalog")
    
    # 2. (Optional) Seed the database if running for the first time
    seed_database(pinecone_manager)
    
    # 3. Initialize LangChain Agent
    assistant = LangchainTVAssistant(pinecone_manager)
    session_id = "user_session_101"

    print("\n==============================================")
    print("🖥️  Welcome to the LangChain TV Assistant! 🖥️")
    print("==============================================\n")
    print("Try asking: 'Find me an OLED TV under 120000 INR'")
    print("Follow up with: 'Does it have a 120Hz refresh rate?'\n")

    while True:
        try:
            user_input = input("\nYou: ")
            if user_input.lower() in ["exit", "quit", "q"]:
                break
                
            response = assistant.ask(session_id, user_input)
            print(f"\nAI: {response}")
            
        except KeyboardInterrupt:
            break

if __name__ == "__main__":
    main()