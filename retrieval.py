from langchain_classic.chains.query_constructor.base import AttributeInfo
from langchain_classic.retrievers.self_query.base import SelfQueryRetriever
from langchain_classic.chains.history_aware_retriever import (
    create_history_aware_retriever)
from langchain_classic.chains.retrieval import create_retrieval_chain
from langchain_classic.chains.combine_documents import create_stuff_documents_chain
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder, PromptTemplate
from langchain_openai import ChatOpenAI
from langchain_core.chat_history import BaseChatMessageHistory
from langchain_community.chat_message_histories import ChatMessageHistory
from langchain_core.runnables.history import RunnableWithMessageHistory
from database import PineconeManager

class LangchainTVAssistant:
    def __init__(self, pinecone_manager: PineconeManager):
        self.llm = ChatOpenAI(model="gpt-4o", temperature=0)
        self.vectorstore = pinecone_manager.get_vectorstore()
        self.session_store = {}
        self.chain = self._build_conversational_chain()

    def _build_retriever(self) -> SelfQueryRetriever:
        """
        Builds a Self-Querying Retriever. 
        It uses an LLM to parse natural language to Pinecone Metadata Filters.
        """
        document_content_description = "A product description of a Television model, including its special features and coupon discounts."
        
        # Define searchable schema matching our newly scraped metadata
        metadata_field_info = [
            AttributeInfo(name="brand", description="Brand of the TV (e.g., Sony, Samsung, LG, Xiaomi)", type="string"),
            AttributeInfo(name="mrp_price_inr", description="Maximum Retail Price of the TV in INR", type="float"),
            AttributeInfo(name="selling_price_inr", description="Current selling or buy button price in INR. Use this for price filters (e.g., 'under 50000')", type="float"),
            AttributeInfo(name="screen_size_inches", description="Screen size in inches", type="float"),
            AttributeInfo(name="display_technology", description="Display panel type (e.g., OLED, QLED, LED)", type="string"),
            AttributeInfo(name="resolution_type", description="Resolution (e.g., '4K', '8K', 'Full HD', 'HD Ready')", type="string"),
            AttributeInfo(name="refresh_rate_hz", description="Refresh rate in Hertz. (For gaming, typically >= 120)", type="float"),
            AttributeInfo(name="rating", description="Customer review rating out of 5", type="float"),
        ]

        return SelfQueryRetriever.from_llm(
            llm=ChatOpenAI(model="gpt-4o-mini", temperature=0), # Use cheaper model for parsing intent
            vectorstore=self.vectorstore,
            document_contents=document_content_description,
            metadata_field_info=metadata_field_info,
            enable_limit=True,
            verbose=False
        )

    def _build_conversational_chain(self):
        retriever = self._build_retriever()

        # 1. Contextualize the user's question based on history
        contextualize_q_system_prompt = (
            "Given a chat history and the latest user question "
            "which might reference context in the chat history, "
            "formulate a standalone question which can be understood "
            "without the chat history. Do NOT answer the question, "
            "just reformulate it if needed and otherwise return it as is."
        )
        contextualize_q_prompt = ChatPromptTemplate.from_messages([
            ("system", contextualize_q_system_prompt),
            MessagesPlaceholder("chat_history"),
            ("human", "{input}"),
        ])
        
        history_aware_retriever = create_history_aware_retriever(
            self.llm, retriever, contextualize_q_prompt
        )

        # 2. Answer Generation Chain (Updated for new scraped data context)
        qa_system_prompt = (
            "You are a helpful and knowledgeable TV e-commerce assistant.\n"
            "Use the following pieces of retrieved product context to answer the question.\n"
            "If you don't find a matching product in the context, say that you couldn't find a TV matching the exact criteria.\n"
            "Always mention the current selling price in INR. If there is a coupon discount available in the context, make sure to highlight it! "
            "Also, mention the key special features when recommending a product.\n\n"
            "{context}"
        )
        qa_prompt = ChatPromptTemplate.from_messages([
            ("system", qa_system_prompt),
            MessagesPlaceholder("chat_history"),
            ("human", "{input}"),
        ])
        
        # Define how each retrieved document should be formatted to expose metadata to the LLM
        document_prompt = PromptTemplate.from_template(
            "{page_content}\n"
            "Selling Price: {selling_price_inr} INR\n"
            "MRP: {mrp_price_inr} INR\n"
            "Rating: {rating}/5"
        )
        
        question_answer_chain = create_stuff_documents_chain(
            self.llm, 
            qa_prompt,
            document_prompt=document_prompt # Pass the custom document prompt here
        )

        # 3. Combine into final Retrieval Chain
        rag_chain = create_retrieval_chain(history_aware_retriever, question_answer_chain)

        # 4. Wrap with message history state management
        return RunnableWithMessageHistory(
            rag_chain,
            self._get_session_history,
            input_messages_key="input",
            history_messages_key="chat_history",
            output_messages_key="answer",
        )

    def _get_session_history(self, session_id: str) -> BaseChatMessageHistory:
        if session_id not in self.session_store:
            self.session_store[session_id] = ChatMessageHistory()
        return self.session_store[session_id]

    def ask(self, session_id: str, question: str) -> dict:
        response = self.chain.invoke(
            {"input": question},
            config={"configurable": {"session_id": session_id}}
        )
        # Returning both the text answer and the source context documents
        return {
            "answer": response["answer"],
            "context": response["context"]
        }