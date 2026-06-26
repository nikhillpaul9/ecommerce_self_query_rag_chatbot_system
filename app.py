import streamlit as st
import uuid
from main import setup_pipeline # Refers directly to main.py for pipeline execution

# --- 1. Page Configuration ---
def configure_page():
    """Configures the Streamlit page layout and metadata."""
    st.set_page_config(page_title="AI TV Assistant", page_icon="📺", layout="wide")
    st.title("📺 AI TV E-Commerce Assistant")
    st.markdown("Your smart shopping companion for finding the perfect television.")

# --- 2. Session Management ---
def initialize_session():
    """Initializes session state variables for conversational memory."""
    if "session_id" not in st.session_state:
        st.session_state.session_id = str(uuid.uuid4())
    if "messages" not in st.session_state:
        st.session_state.messages = []

# --- 3. Backend Pipeline Initialization ---
@st.cache_resource(show_spinner="Connecting to Pinecone Vector Database...")
def load_backend():
    """Loads the RAG pipeline by referring to main.py."""
    return setup_pipeline()

# --- 4. UI Components ---
def render_sidebar():
    """Renders the sidebar controls and information."""
    with st.sidebar:
        st.header("⚙️ Controls")
        if st.button("🗑️ Clear Chat History", use_container_width=True):
            st.session_state.messages = []
            st.session_state.session_id = str(uuid.uuid4())
            st.rerun()
            
        st.divider()
        st.subheader("💡 Assistant Capabilities")
        st.markdown("""
        - **Filter by Price:** *"Find TVs under ₹50,000"*
        - **Filter by Specs:** *"Show me 4K OLED TVs"*
        - **Compare Features:** *"Which TV is best for PS5 gaming?"*
        - **Find Discounts:** *"Are there any coupon offers?"*
        """)
        
        st.divider()
        st.success("🟢 **System Online**\n\nConnected to Vector Store")

def render_chat_history():
    """Displays all previous chat messages in the UI."""
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            
            # Render source products if they exist for this message
            if "sources" in message and message["sources"]:
                st.markdown("#### 🛒 Recommended Products")
                cols = st.columns(min(3, len(message["sources"])))
                for idx, prod in enumerate(message["sources"][:3]):
                    with cols[idx]:
                        if prod.get("image_url"):
                            st.image(prod["image_url"], use_container_width=True)
                        st.markdown(f"**{prod.get('title', 'TV')[:45]}...**")
                        st.markdown(f"**Price:** ₹{prod.get('selling_price_inr', 'N/A')}")
                        if prod.get("url"):
                            st.markdown(f"[🔗 Buy on Amazon]({prod['url']})")

def process_user_input(assistant):
    """Handles the user input and AI response generation."""
    if prompt := st.chat_input("I'm looking for a 55-inch LG OLED TV..."):
        
        # Display and save user message
        with st.chat_message("user"):
            st.markdown(prompt)
        st.session_state.messages.append({"role": "user", "content": prompt})

        # Generate, display, and save AI response
        with st.chat_message("assistant"):
            with st.spinner("Searching for the perfect TV..."):
                try:
                    result = assistant.ask(st.session_state.session_id, prompt)
                    answer = result["answer"]
                    sources = result["context"]
                    
                    st.markdown(answer)
                    
                    # Extract unique products from the retrieved context
                    unique_products = []
                    seen_ids = set()
                    for doc in sources:
                        pid = doc.metadata.get("product_id")
                        if pid and pid not in seen_ids:
                            seen_ids.add(pid)
                            unique_products.append(doc.metadata)
                    
                    # Display the product images and links
                    if unique_products:
                        st.markdown("#### 🛒 Recommended Products")
                        cols = st.columns(min(3, len(unique_products)))
                        for idx, prod in enumerate(unique_products[:3]):
                            with cols[idx]:
                                if prod.get("image_url"):
                                    st.image(prod["image_url"], use_container_width=True)
                                st.markdown(f"**{prod.get('title', 'TV')[:45]}...**")
                                st.markdown(f"**Price:** ₹{prod.get('selling_price_inr', 'N/A')}")
                                if prod.get("url"):
                                    st.markdown(f"[🔗 Buy on Amazon]({prod['url']})")
                    
                    # Save both text answer and sources to session state
                    st.session_state.messages.append({
                        "role": "assistant", 
                        "content": answer,
                        "sources": unique_products
                    })
                except Exception as e:
                    st.error(f"⚠️ An error occurred: {e}")

# --- 5. Main Orchestrator ---
def main_app():
    """Main orchestrator for the Streamlit application."""
    configure_page()
    initialize_session()
    
    # Refer to main.py to get the running pipeline
    assistant = load_backend()
    
    render_sidebar()
    render_chat_history()
    process_user_input(assistant)

if __name__ == "__main__":
    main_app()