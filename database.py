import os
import time
from pinecone import Pinecone, ServerlessSpec
from langchain_pinecone import PineconeVectorStore
from langchain_openai import OpenAIEmbeddings
from typing import List
from langchain_core.documents import Document

class PineconeManager:
    def __init__(self, index_name: str = "tv-catalog"):
        self.index_name = index_name
        
        pinecone_api_key = os.getenv("PINECONE_API_KEY")
        if not pinecone_api_key:
            raise ValueError("PINECONE_API_KEY is not set.")
            
        self.pc = Pinecone(api_key=pinecone_api_key)
        self.embeddings = OpenAIEmbeddings(model="text-embedding-3-small")
        self._ensure_index_exists()

    def _ensure_index_exists(self):
        """Creates a Pinecone Serverless Index if it doesn't already exist."""
        existing_indexes = [index_info["name"] for index_info in self.pc.list_indexes()]
        
        if self.index_name not in existing_indexes:
            print(f"Creating Pinecone index: '{self.index_name}'...")
            self.pc.create_index(
                name=self.index_name,
                dimension=1536, # Dimension for text-embedding-3-small
                metric="cosine",
                spec=ServerlessSpec(
                    cloud="aws",
                    region="us-east-1"
                )
            )
            # Wait for the index to be fully initialized
            while not self.pc.describe_index(self.index_name).status["ready"]:
                time.sleep(1)
            print("Index created successfully.")
            
        self.vectorstore = PineconeVectorStore(
            index_name=self.index_name,
            embedding=self.embeddings
        )

    def upsert_documents(self, documents: List[Document]):
        """Injects LangChain Documents into Pinecone."""
        self.vectorstore.add_documents(documents)
        print(f"Upserted {len(documents)} documents to Pinecone.")

    def get_vectorstore(self) -> PineconeVectorStore:
        return self.vectorstore
    
    def delete_all_documents(self):
        """Deletes all records from the Pinecone index."""
        print("Clearing existing records from Pinecone...")
        try:
            index = self.pc.Index(self.index_name)
            index.delete(delete_all=True)
            print("Successfully cleared all records.")
        except Exception as e:
            print(f"Failed to delete records: {e}")