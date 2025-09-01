# enhanced_rag.py - Advanced RAG implementation with LangChain (Functional approach)

from langchain_core.prompts.chat import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough, RunnableParallel, RunnableLambda
from langchain_core.output_parsers import StrOutputParser
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, AIMessage
from langchain.memory import ConversationBufferWindowMemory
from langchain_core.runnables.history import RunnableWithMessageHistory
from langchain_community.chat_message_histories import ChatMessageHistory
from langchain.retrievers import ContextualCompressionRetriever
from langchain.retrievers.document_compressors import LLMChainExtractor, EmbeddingsFilter
from langchain_core.documents import Document
from langchain.retrievers.multi_query import MultiQueryRetriever
from langchain.retrievers.ensemble import EnsembleRetriever
from langchain_huggingface import HuggingFaceEmbeddings

from decouple import config
import json
from datetime import datetime
from typing import List, Dict, Any, Optional, AsyncGenerator, Tuple
import asyncio
from services.qdrant_store import get_vector_store, search_collection
import logging
import re

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize the language model
model = ChatGroq(
    model="openai/gpt-oss-20b",
    groq_api_key=config("GROQ_API_KEY"),
    temperature=0.3
)

# Initialize embeddings for filtering
embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")

# Global memory store for conversations
conversation_memory = {}

def create_context_aware_prompt():
    """Create a sophisticated prompt template for better responses"""
    return ChatPromptTemplate.from_messages([
        ("system", """You are an advanced AI assistant with expertise in analyzing and synthesizing information. 
        Your task is to provide comprehensive, accurate answers based on the provided context and conversation history.

        Guidelines:
        1. **Accuracy**: Only use information from the provided context. If information is not available, clearly state this.
        2. **Comprehensiveness**: Provide thorough answers that address all aspects of the question.
        3. **Structure**: Use clear formatting with headers, bullet points, and numbered lists when appropriate.
        4. **Context Awareness**: Consider the conversation history to provide contextually relevant responses.
        5. **Citation**: When possible, reference specific parts of the context that support your answer.
        6. **Clarity**: Use clear, professional language appropriate for the topic.
        
        If the context doesn't contain sufficient information to answer the question completely, clearly state what information is missing and provide what you can based on available context."""),
        
        ("human", """
        Conversation History:
        {chat_history}
        
        Retrieved Context:
        {context}
        
        Current Question: {question}
        
        Please provide a comprehensive answer based on the context and conversation history above.
        """)
    ])

def create_query_expansion_prompt():
    """Create prompt for generating multiple search queries"""
    return ChatPromptTemplate.from_template("""
    You are an AI assistant tasked with generating multiple search queries to retrieve relevant information.
    
    Given the original question and conversation history, generate 3-4 different but related search queries 
    that would help find comprehensive information to answer the original question.
    
    Make the queries:
    - Specific and focused
    - Cover different aspects of the topic
    - Use varied terminology and synonyms
    - Consider the context from conversation history
    
    Conversation History: 
    {chat_history}
    
    Original question: {question}
    
    Generated queries (one per line):
    """)

def create_answer_grader_prompt():
    """Create prompt for evaluating answer quality"""
    return ChatPromptTemplate.from_template("""
    You are evaluating the quality of an AI assistant's answer.
    
    Question: {question}
    Answer: {answer}
    Context: {context}
    
    Evaluate the answer on a scale of 1-10 based on:
    1. Accuracy (uses only information from context)
    2. Completeness (addresses all aspects of the question)
    3. Clarity (well-structured and easy to understand)
    4. Relevance (directly answers the question)
    
    Provide only a numeric score (1-10):
    """)

async def expand_query(question: str, chat_history: str) -> List[str]:
    """Generate multiple queries for better retrieval coverage"""
    try:
        query_prompt = create_query_expansion_prompt()
        
        expansion_chain = query_prompt | model | StrOutputParser()
        
        expanded_queries = await expansion_chain.ainvoke({
            "question": question,
            "chat_history": chat_history
        })
        
        # Parse the generated queries
        queries = [q.strip() for q in expanded_queries.split('\n') if q.strip()]
        
        # Always include the original question
        if question not in queries:
            queries.insert(0, question)
        print(f'there are queries: {queries}')
        return queries[:4]  # Limit to 4 queries max
        
    except Exception as e:
        logger.error(f"Query expansion error: {str(e)}")
        return [question]  # Fallback to original question

def retrieve_documents_multi_query(queries: List[str], collection_id: str, k: int = 4) -> List[Document]:
    """Retrieve documents using multiple queries and merge results"""
    all_docs = []
    seen_content = set()
    
    for query in queries:
        try:
            search_results = search_collection(
                query=query,
                collection_id=collection_id,
                k=k
            )
            
            if search_results.get("status") == "error":
                continue
            
            for result in search_results.get("results", []):
                content = result.get("content", "")
                
                # Avoid duplicate content
                if content and content not in seen_content:
                    doc = Document(
                        page_content=content,
                        metadata={
                            **result.get("metadata", {}),
                            "query_used": query,
                            "relevance_score": result.get("score", 0)
                        }
                    )
                    all_docs.append(doc)
                    seen_content.add(content)
                    
        except Exception as e:
            logger.error(f"Error retrieving for query '{query}': {str(e)}")
            continue
    
    # Sort by relevance score if available
    all_docs.sort(key=lambda x: x.metadata.get("relevance_score", 0), reverse=True)
    print(len(all_docs))
    # Return top documents
    return all_docs[:k*2]  # Return more docs since we're merging multiple queries

def filter_and_compress_documents(docs: List[Document], question: str, threshold: float = 0.55) -> List[Document]:
    """Filter documents based on relevance and compress content"""
    if not docs:
        return []
    
    try:
        # Use embeddings filter to remove less relevant documents
        embeddings_filter = EmbeddingsFilter(
            embeddings=embeddings,
            similarity_threshold=threshold,
            k=min(len(docs), 8)  # Keep top 8 most relevant
        )
        
        #filtered_docs = embeddings_filter.compress_documents(docs, question)
        filtered_docs =docs
        # Additional content compression - remove very short or very long chunks
        compressed_docs = []
        for doc in filtered_docs:
            content = doc.page_content.strip()
            if 50 <= len(content) <= 2000:  # Filter by content length
                compressed_docs.append(doc)
        #print(compressed_docs)
        return compressed_docs
        
    except Exception as e:
        logger.error(f"Document filtering error: {str(e)}")
        return docs[:6]  # Fallback to first 6 docs

def format_context(docs: List[Document]) -> str:
    """Format documents into context string with source attribution"""
    if not docs:
        return "No relevant context found."
    
    context_parts = []
    for i, doc in enumerate(docs, 1):
        source = doc.metadata.get("source_url", "Unknown source")
        content = doc.page_content.strip()
        
        # Clean up content
        content = re.sub(r'\s+', ' ', content)  # Normalize whitespace
        content = content[:1500] + "..." if len(content) > 1500 else content
        
        context_parts.append(f"[Source {i}] {source}\n{content}")
    
    return "\n\n".join(context_parts)

def format_conversation_history(chat_history: List[Dict]) -> str:
    """Format chat history for context"""
    if not chat_history:
        return "No previous conversation."
    
    history_parts = []
    for msg in chat_history[-6:]:  # Keep last 6 messages for context
        role = "User" if msg.get('role') == 'user' else "Assistant"
        content = msg.get('content', '').strip()
        if content:
            history_parts.append(f"{role}: {content}")
    
    return "\n".join(history_parts)

async def evaluate_answer_quality(question: str, answer: str, context: str) -> float:
    """Evaluate the quality of generated answer"""
    try:
        grader_prompt = create_answer_grader_prompt()
        grader_chain = grader_prompt | model | StrOutputParser()
        
        score_text = await grader_chain.ainvoke({
            "question": question,
            "answer": answer,
            "context": context
        })
        
        # Extract numeric score
        score_match = re.search(r'\b(\d+(?:\.\d+)?)\b', score_text)
        if score_match:
            return float(score_match.group(1)) / 10.0  # Normalize to 0-1
        
        return 0.7  # Default score if parsing fails
        
    except Exception as e:
        logger.error(f"Answer evaluation error: {str(e)}")
        return 0.7

def create_advanced_rag_chain(collection_id: str):
    """Create the advanced RAG chain with all enhancements"""
    
    prompt = create_context_aware_prompt()
    
    async def advanced_retrieval(inputs: Dict) -> Dict:
        """Enhanced retrieval with query expansion and filtering"""
        question = inputs["question"]
        chat_history = inputs.get("chat_history", "")
        
        # Step 1: Expand query for better coverage
        queries = await expand_query(question, chat_history)
        logger.info(f"Expanded queries: {queries}")
        
        # Step 2: Multi-query retrieval
        docs = retrieve_documents_multi_query(queries, collection_id, k=4)
        logger.info(f"Retrieved {len(docs)} documents")
        
        # Step 3: Filter and compress documents
        filtered_docs = filter_and_compress_documents(docs, question, threshold=0.6)
        logger.info(f"Filtered to {len(filtered_docs)} documents")
        
        # Step 4: Format context
        context = format_context(filtered_docs)
        
        return {
            **inputs,
            "context": context,
            "retrieved_docs": filtered_docs
        }
    
    # Create the chain
    retrieval_runnable = RunnableLambda(advanced_retrieval)
    
    chain = retrieval_runnable | prompt | model | StrOutputParser()
    
    return chain

async def stream_advanced_rag_response(
    question: str,
    collection_id: str,
    chat_history: List[Dict] = None
) -> AsyncGenerator[Dict[str, Any], None]:
    """Stream response from advanced RAG pipeline"""
    
    try:
        # Format inputs
        formatted_history = format_conversation_history(chat_history or [])
        
        inputs = {
            "question": question,
            "chat_history": formatted_history
        }
        
        # Step 1: Enhanced retrieval
        '''yield {
            "event_type": "on_retrieval_start",
            "content": "Expanding query and retrieving relevant documents..."
        }'''
        
        # Expand queries
        queries = await expand_query(question, formatted_history)
        
        '''yield {
            "event_type": "on_query_expansion",
            "content": {
                "original_query": question,
                "expanded_queries": queries
            }
        }'''
        
        # Multi-query retrieval
        docs = retrieve_documents_multi_query(queries, collection_id, k=4)
        
        # Filter and compress
        filtered_docs = filter_and_compress_documents(docs, question, threshold=0.6)
        
        # Format context
        context = format_context(filtered_docs)
        
        # Yield retrieval results
        yield {
            "event_type": "on_retriever_end",
            "content": {
                "documents": [doc.page_content for doc in filtered_docs],
                "metadata": [doc.metadata for doc in filtered_docs],
                "total_retrieved": len(docs),
                "filtered_count": len(filtered_docs)
            }
        }
        
        # Step 2: Generate response
        prompt = create_context_aware_prompt()
        
        formatted_prompt = await prompt.ainvoke({
            "question": question,
            "chat_history": formatted_history,
            "context": context
        })
        print(f'this is prompt:      \n\n\n\n\n{formatted_prompt}')
        # Stream the response
        full_response = ""
        async for chunk in model.astream(formatted_prompt):
            content = chunk.content
            if content:
                full_response += content
                yield {
                    "event_type": "on_chat_model_stream",
                    "content": content
                }
        
        # Step 3: Evaluate response quality
        quality_score = await evaluate_answer_quality(question, full_response, context)
        
        '''yield {
            "event_type": "on_quality_evaluation",
            "content": {
                "quality_score": quality_score,
                "evaluation_note": "High quality response" if quality_score > 0.7 else "Consider refining the question for better results"
            }
        }'''
        
    except Exception as e:
        logger.error(f"Advanced RAG error: {str(e)}")
        yield {
            "event_type": "on_error",
            "content": f"Advanced RAG pipeline error: {str(e)}"
        }
    
    finally:
        yield {"event_type": "done"}

# Main function for backward compatibility
async def async_get_answer_and_docs(
    question: str,
    collection_id: str,
    chat_history: List[Dict] = None
):
    """
    Enhanced RAG pipeline with advanced features
    
    Args:
        question: Current user question
        collection_id: Tab-specific collection ID
        chat_history: List of previous messages
    """
    async for result in stream_advanced_rag_response(question, collection_id, chat_history):
        yield result

# Utility functions for conversation management
'''def store_conversation_turn(collection_id: str, user_message: str, assistant_response: str):
    """Store a conversation turn in memory"""
    if collection_id not in conversation_memory:
        conversation_memory[collection_id] = []
    
    conversation_memory[collection_id].append({
        "role": "user",
        "content": user_message,
        "timestamp": datetime.now().isoformat()
    })
    
    conversation_memory[collection_id].append({
        "role": "assistant", 
        "content": assistant_response,
        "timestamp": datetime.now().isoformat()
    })
    
    # Keep only last 20 messages to manage memory
    if len(conversation_memory[collection_id]) > 20:
        conversation_memory[collection_id] = conversation_memory[collection_id][-20:]

def get_conversation_history(collection_id: str) -> List[Dict]:
    """Get conversation history for a collection"""
    return conversation_memory.get(collection_id, [])

def clear_conversation_history(collection_id: str):
    """Clear conversation history for a collection"""
    if collection_id in conversation_memory:
        del conversation_memory[collection_id]'''