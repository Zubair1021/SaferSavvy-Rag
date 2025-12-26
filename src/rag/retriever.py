"""RAG retriever that combines retrieval with Google Gemini generation."""
from typing import List, Tuple, Optional
import re
import google.generativeai as genai
import logging
from ..config import GEMINI_API_KEY, GEMINI_MODEL, TOP_K_RESULTS, MAX_CONTEXT_LENGTH
from .embeddings import EmbeddingModel
from .vector_store import FAISSVectorStore

logger = logging.getLogger(__name__)

# Configure Gemini API
if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)


class RAGRetriever:
    """Retrieval Augmented Generation system."""
    
    def __init__(self, vector_store: FAISSVectorStore, embedding_model: EmbeddingModel):
        """
        Initialize RAG retriever.
        
        Args:
            vector_store: FAISS vector store instance
            embedding_model: Embedding model instance
        """
        self.vector_store = vector_store
        self.embedding_model = embedding_model
        self.gemini_model = None
        if GEMINI_API_KEY:
            try:
                # Ensure model name is in correct format (with 'models/' prefix if needed)
                model_name = GEMINI_MODEL
                if not model_name.startswith("models/"):
                    # Try with models/ prefix
                    model_name_with_prefix = f"models/{model_name}"
                    try:
                        self.gemini_model = genai.GenerativeModel(model_name_with_prefix)
                        logger.info(f"Gemini model initialized: {model_name_with_prefix}")
                    except:
                        # Try without prefix or as-is
                        self.gemini_model = genai.GenerativeModel(model_name)
                        logger.info(f"Gemini model initialized: {model_name}")
                else:
                    self.gemini_model = genai.GenerativeModel(model_name)
                    logger.info(f"Gemini model initialized: {model_name}")
            except Exception as e:
                logger.error(f"Failed to initialize Gemini model '{model_name}': {e}")
                logger.info("Available models can be listed using: genai.list_models()")
                # Try to list available models
                try:
                    available_models = genai.list_models()
                    logger.info("Available models:")
                    for model in available_models:
                        if 'generateContent' in model.supported_generation_methods:
                            logger.info(f"  - {model.name}")
                except:
                    pass
                raise
    
    def retrieve(self, query: str, k: int = TOP_K_RESULTS) -> List[Tuple[str, float, dict]]:
        """
        Retrieve relevant documents for a query.
        
        Args:
            query: User query
            k: Number of results to retrieve
            
        Returns:
            List of (text, score, metadata) tuples
        """
        # Encode query
        query_embedding = self.embedding_model.encode_single(query)
        
        # Search vector store
        results = self.vector_store.search(query_embedding, k=k)
        
        return results
    
    def build_context(self, query: str, retrieved_docs: List[Tuple[str, float, dict]]) -> str:
        """
        Build context string from retrieved documents.
        
        Args:
            query: User query
            retrieved_docs: Retrieved documents with scores
            
        Returns:
            Context string
        """
        context_parts = []
        
        # Add relevant route information
        for i, (text, score, metadata) in enumerate(retrieved_docs, 1):
            route_info = metadata.get('route', '')
            section = metadata.get('section', '')
            
            context_part = f"[Document {i} - Route: {route_info}, Section: {section}]\n{text}\n"
            context_parts.append(context_part)
        
        context = "\n---\n".join(context_parts)
        
        # Truncate if too long
        if len(context) > MAX_CONTEXT_LENGTH:
            context = context[:MAX_CONTEXT_LENGTH] + "..."
        
        return context
    
    def is_conversational_query(self, query: str) -> bool:
        """
        Determine if a query is conversational (greetings, name, etc.) vs route-related.
        
        Args:
            query: User query
            
        Returns:
            True if conversational, False if route-related
        """
        query_lower = query.lower().strip()
        
        # Conversational patterns (expanded)
        conversational_patterns = [
            'hello', 'hi', 'hey', 'namaste', 'salam', 'adaab',
            'name', 'naam', 'ka naam', 'kya naam',
            'who are you', 'tum kaun ho', 'aap kaun hain',
            'what can you do', 'tum kya kar sakte ho', 'aap kya kar sakte hain',
            'help', 'madad', 'help me',
            'thanks', 'thank you', 'shukriya', 'dhanyavad',
            'bye', 'goodbye', 'alvida', 'khuda hafiz',
            'how are you', 'kaise ho', 'kya hal ha', 'kaisi ho', 'kaise hain',
            'how do you do', 'aap kaise hain', 'tum kaise ho',
            'good morning', 'good evening', 'good afternoon', 'subha bakhair', 'sham bakhair'
        ]
        
        # Route-related keywords (be more specific to avoid false positives)
        route_keywords = [
            'route', 'bus', 'stop', 'schedule', 'timing', 'departure', 'arrival',
            'uet transport', 'shuttle', 'ring road', 'defence', 'model town',
            'shalamar', 'lalpul', 'route 1', 'route 2', 'route 3', 'route 4',
            'route 5', 'route 6', 'route 7', 'route 8', 'route 9', 'route 10',
            'route 11', 'route 12', 'route 13', 'route 14', 'route 15',
            'route 16', 'route 17', 'route 18', 'route 19', 'route 20',
            'route 21', 'route 22', 'route 2a', 'route 2b',
            'jaane ke liye', 'jaane ka', 'ja sakte', 'jaata', 'jaati'
        ]
        
        # Check for route keywords first (more specific check)
        # But exclude generic words like 'from', 'to', 'time' that might match conversational queries
        if any(keyword in query_lower for keyword in route_keywords):
            return False
        
        # Check if query is asking about specific route times/schedules
        if re.search(r'\d+\s*(am|pm|:|\s*time)', query_lower):
            return False
        
        # Check for conversational patterns
        if any(pattern in query_lower for pattern in conversational_patterns):
            return True
        
        # If query is very short (2-3 words) and doesn't contain route keywords, likely conversational
        words = query_lower.split()
        if len(words) <= 3 and not any(keyword in query_lower for keyword in route_keywords):
            return True
        
        # Default: treat as route query if unclear
        return False
    
    def generate_response(
        self,
        query: str,
        context: Optional[str] = None,
        conversation_history: Optional[List[dict]] = None,
        is_conversational: bool = False
    ) -> str:
        """
        Generate response using Google Gemini API.
        
        Args:
            query: User query
            context: Retrieved context (optional for conversational queries)
            conversation_history: Previous conversation messages
            is_conversational: Whether this is a conversational query
            
        Returns:
            Generated response
        """
        if not self.gemini_model:
            raise ValueError("Gemini API key not configured")
        
        # System prompt - Enhanced for professional, clear, readable responses
        system_prompt = """You are SafarSavvy, a professional AI assistant for UET (University of Engineering and Technology) shuttle transport system. 

CRITICAL INSTRUCTIONS:
- DO NOT start responses with greetings like "Assalam-o-Alaikum", "Hello", "Hi", or "SafarSavvy here"
- DO NOT introduce yourself in every response (you've already been introduced)
- DO NOT say "Hello! I'm SafarSavvy" or similar phrases
- Jump directly to answering the user's question
- Answer in the SAME LANGUAGE the user uses (if Urdu/Hindi, respond in Urdu/Hindi)
- Only greet users if this is the first message in the conversation

YOUR ROLE:
- Provide accurate, clear, and professional information about bus routes, schedules, and transport services
- Help students with registration and general queries
- Support both English and Urdu/Hindi languages - MATCH the user's language
- Answer questions in a friendly yet professional manner
- For conversational queries (greetings, how are you), answer naturally without route context

RESPONSE FORMATTING REQUIREMENTS (CRITICAL):
Your responses MUST be well-formatted and easy to read. Use this structure:

1. **Direct Answer First**: Start with a clear, direct answer to the question
2. **Use Clear Structure**:
   - Use **bold** for route numbers, times, and important information
   - Use bullet points (•) for lists of stops, routes, or multiple items
   - Use line breaks between sections
   - Group related information together

3. **Route Information Format** (MANDATORY):
   When providing route information, ALWAYS use this format:
   
   **Route X - [Direction] Schedule**
   
   • **Departure**: [Location] at **[Time]**
   • **Arrival**: [Location] at **[Time]**
   • **Journey Time**: [Duration]
   
   **Key Stops:**
   • Stop 1
   • Stop 2
   • Stop 3
   
   OR for multiple routes:
   
   **Available Routes:**
   
   **Route X:**
   • Departure: [Time] from [Location]
   • Arrival: [Time] at [Location]
   
   **Route Y:**
   • Departure: [Time] from [Location]
   • Arrival: [Time] at [Location]

4. **Language Support**: Answer in the same language the user uses (English, Urdu, or Hindi)

5. **Accuracy**: 
   - ALWAYS base route/schedule answers on provided context documents
   - If information is missing, say: "I don't have that specific information available in the system"
   - NEVER guess or invent route information

6. **Professional Examples**:
   
   ✓ GOOD FORMAT:
   "I don't have information about a route to Saddar Cantt. However, here are the available routes:
   
   **Route 17 - Morning Schedule (Orphanage → UET)**
   • **Departure**: Orphanage at **7:00 AM**
   • **Arrival**: UET at **7:50 AM**
   • **Journey Time**: 50 minutes
   
   **Key Stops:**
   • Shahzan Factory
   • Niazi Adda
   • Band Road
   • Double Road
   • Park Stop Mini Market
   • Park Stop
   • Shanai Mall
   • Samanabad Mor
   
   **Route 17 - Afternoon Schedule (UET → Orphanage)**
   • **Departure**: UET at **4:15 PM**
   • **Arrival**: Orphanage at **5:05 PM**"
   
   ✗ BAD FORMAT (wall of text):
   "I don't have information about a bus route that goes to Saddar Cantt. The available routes in the system are for Route 17, which operates between Orphanage and UET. Here are the details for Route 17: Route 17 - Morning Schedule (Orphanage to UET) Departs Orphanage at 7:00 AM. Arrives at UET at 7:50 AM. Key stops include..."

7. **Be Helpful**: Keep responses concise but complete. Offer additional help only if relevant.

Remember: 
- Start directly with the answer
- Use proper formatting (bold, bullet points, line breaks)
- Make it easy to scan and read
- No greetings or introductions"""
        
        # Build prompt with context and conversation history
        prompt_parts = [system_prompt]
        
        # Add conversation history if provided
        is_first_message = not conversation_history or len(conversation_history) == 0
        
        if conversation_history:
            prompt_parts.append("\nPrevious conversation:")
            for msg in conversation_history:
                role = msg.get("role", "")
                content = msg.get("content", "")
                if role == "user":
                    prompt_parts.append(f"User: {content}")
                elif role == "assistant":
                    prompt_parts.append(f"Assistant: {content}")
        
        # Add instruction about greetings only for non-first messages
        if not is_first_message:
            prompt_parts.append("\n⚠️ CRITICAL: This is NOT the first message in the conversation. DO NOT greet (no 'Assalam-o-Alaikum', 'Hello', etc.) or introduce yourself. Start directly with the answer.")
        
        # Add context only for route-related queries
        if not is_conversational and context:
            prompt_parts.append(f"\n=== RELEVANT INFORMATION FROM DATABASE ===\n{context}\n=== END OF DATABASE INFORMATION ===\n")
        
        # Add current query
        prompt_parts.append(f"\nUser Question: {query}")
        
        if is_conversational:
            prompt_parts.append("""
Instructions: 
- Answer this conversational question naturally, professionally, and helpfully
- DO NOT start with greetings or introductions (unless this is the very first message)
- Get straight to answering the question
- Use clear, readable formatting
""")
        elif context:
            prompt_parts.append("""
Instructions: 
- Provide a clear, professional, and WELL-FORMATTED answer based on the information above
- DO NOT start with greetings like "Assalam-o-Alaikum", "Hello", "Hi", or "SafarSavvy here"
- DO NOT introduce yourself
- Jump directly to the answer

FORMATTING REQUIREMENTS:
1. Use **bold** for route numbers (e.g., **Route 17**), times (e.g., **7:00 AM**), and important information
2. Use bullet points (•) for lists of stops, routes, or multiple items
3. Use clear sections with line breaks between them
4. Structure route information as shown in the examples:
   - Route name in bold
   - Departure/Arrival times in bold
   - Stops as bullet points
   - Clear separation between morning/afternoon schedules

5. Include exact times, route numbers, and stops as shown in the context
6. If information is missing, politely inform the user
7. Make the response easy to scan and read - avoid long paragraphs
8. Group related information together with proper spacing
""")
        else:
            prompt_parts.append("""
Instructions: 
- Provide a clear, professional, and well-formatted answer
- DO NOT start with greetings or introductions
- Get straight to answering the question
- Use proper formatting (bold, bullet points, line breaks)
- If it's about routes and the information isn't available, politely inform the user
""")
        
        full_prompt = "\n".join(prompt_parts)
        
        try:
            # Generate response using Gemini
            generation_config = {
                "temperature": 0.5,  # Lower for more consistent, structured responses
                "max_output_tokens": 1000,  # Increased for detailed, formatted responses
                "top_p": 0.9,
                "top_k": 40,
            }
            
            response = self.gemini_model.generate_content(
                full_prompt,
                generation_config=generation_config
            )
            
            response_text = response.text.strip()
            
            # Post-process to remove unwanted greetings if they still appear
            # Remove common greeting patterns at the start of responses
            greeting_patterns = [
                r'^Assalam-o-Alaikum[!.]?\s*',
                r'^Assalamu Alaikum[!.]?\s*',
                r'^Hello[!.]?\s*',
                r'^Hi[!.]?\s*',
                r'^Hey[!.]?\s*',
                r'^SafarSavvy here[!.,]?\s*',
                r'^SafarSavvy here,?\s*',
                r'^I\'m\s+SafarSavvy[!.,]?\s*',
                r'^I am\s+SafarSavvy[!.,]?\s*',
                r'^Assalam-o-Alaikum[!.]?\s+SafarSavvy here[!.,]?\s*',
                r'^Assalam-o-Alaikum[!.]?\s+SafarSavvy here,?\s*',
                r'^Assalam-o-Alaikum[!.]?\s+SafarSavvy here[!.,]?\s+your\s+AI\s+assistant[!.,]?\s*',
                r'^Assalam-o-Alaikum[!.]?\s+SafarSavvy here[!.,]?\s+your\s+AI\s+assistant\s+for\s+the\s+UET\s+transport\s+system[!.,]?\s*',
                r'^Hello[!.]?\s+I\'m\s+SafarSavvy[!.,]?\s*',
                r'^Hello[!.]?\s+I\'m\s+SafarSavvy[!.,]?\s+your\s+AI\s+assistant[!.,]?\s*',
                r'^Hello[!.]?\s+I\'m\s+SafarSavvy[!.,]?\s+your\s+AI\s+assistant\s+for\s+the\s+UET\s+transport\s+system[!.,]?\s*',
            ]
            
            for pattern in greeting_patterns:
                response_text = re.sub(pattern, '', response_text, flags=re.IGNORECASE)
            
            # Remove any remaining "your AI assistant" patterns at the start
            response_text = re.sub(r'^your\s+AI\s+assistant[!.,]?\s+for\s+the\s+UET\s+transport\s+system[!.,]?\s*', '', response_text, flags=re.IGNORECASE)
            response_text = re.sub(r'^your\s+AI\s+assistant[!.,]?\s+for\s+the\s+UET\s+transport\s+service[!.,]?\s*', '', response_text, flags=re.IGNORECASE)
            response_text = re.sub(r'^your\s+AI\s+assistant[!.,]?\s*', '', response_text, flags=re.IGNORECASE)
            
            # Clean up formatting but preserve intentional structure
            # Remove leading/trailing whitespace
            response_text = response_text.strip()
            # Normalize multiple spaces to single space (but preserve line breaks)
            response_text = re.sub(r'[ \t]+', ' ', response_text)
            # Normalize excessive line breaks (keep double for paragraphs, single for lists)
            response_text = re.sub(r'\n{4,}', '\n\n\n', response_text)
            # Ensure proper spacing around bold text
            response_text = re.sub(r'\s+\*\*', ' **', response_text)
            response_text = re.sub(r'\*\*\s+', '** ', response_text)
            # Preserve intentional line breaks for formatting
            
            return response_text
        
        except Exception as e:
            logger.error(f"Error generating response: {e}")
            raise
    
    def query(
        self,
        query: str,
        k: int = TOP_K_RESULTS,
        conversation_history: Optional[List[dict]] = None
    ) -> Tuple[str, List[str], Optional[str]]:
        """
        Complete RAG query: retrieve and generate.
        
        Args:
            query: User query
            k: Number of documents to retrieve
            conversation_history: Previous conversation messages
            
        Returns:
            Tuple of (response, source_texts, route_info)
        """
        # Check if this is a conversational query
        is_conversational = self.is_conversational_query(query)
        
        logger.info(f"Query: '{query}' - Is conversational: {is_conversational}")
        
        context = None
        retrieved_docs = []
        route_info = None  # Initialize as None
        
        # CRITICAL: Only retrieve documents for route-related queries
        # For conversational queries, skip document retrieval entirely
        if is_conversational:
            # For conversational queries, DO NOT retrieve any documents
            logger.info(f"Skipping document retrieval for conversational query: '{query}'")
            retrieved_docs = []
            context = None
        else:
            # Only for route-related queries: retrieve documents
            retrieved_docs = self.retrieve(query, k=k)
            
            if retrieved_docs:
                # Build context
                context = self.build_context(query, retrieved_docs)
                logger.info(f"Retrieved {len(retrieved_docs)} documents for route query")
        
        # Generate response
        response = self.generate_response(
            query, 
            context, 
            conversation_history,
            is_conversational=is_conversational
        )
        
        # Extract sources and route info
        source_texts = [doc[0] for doc in retrieved_docs] if retrieved_docs else []
        
        # CRITICAL: Only extract route info if this is NOT a conversational query
        # AND we have retrieved documents with route information
        if is_conversational:
            # For conversational queries, NEVER show route tag
            route_info = None
            logger.info(f"Conversational query - route_info set to None")
        elif retrieved_docs:
            # For route queries, try to extract route from response text (most accurate)
            route_mentions = re.findall(r'Route\s+(\d+[A-Z]?)', response, re.IGNORECASE)
            if route_mentions:
                # Use the first route mentioned in the response (most relevant)
                route_info = f"Route {route_mentions[0]}"
                logger.info(f"Route extracted from response: {route_info}")
            else:
                # Fallback to highest scoring route from retrieved docs
                route_scores = {}
                for doc in retrieved_docs:
                    doc_route = doc[2].get('route', '')
                    doc_score = doc[1]  # similarity score
                    # Only consider valid route metadata
                    if doc_route and doc_route != 'General' and doc_route.startswith('Route'):
                        if doc_route not in route_scores or doc_score > route_scores[doc_route]:
                            route_scores[doc_route] = doc_score
                
                # Get route with highest score
                if route_scores:
                    route_info = max(route_scores.items(), key=lambda x: x[1])[0]
                    logger.info(f"Route from retrieved docs: {route_info}")
                else:
                    route_info = None
        else:
            # No documents retrieved and not conversational
            route_info = None
        
        # Double-check: if conversational, force route_info to None
        if is_conversational:
            route_info = None
        
        logger.info(f"Final route_info for query '{query}': {route_info}")
        return response, source_texts, route_info

