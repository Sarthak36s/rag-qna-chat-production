# Initialize embeddings model (reusable across collections)
embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")

# Initialize text splitter (reusable)
text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=1000,
    chunk_overlap=20,
    length_function=len
)

# Initialize Qdrant client globally
qdrant_client = QdrantClient(url=config("QDRANT_URL"), api_key=config("QDRANT_API_KEY"))

# Initialize LLM globally
model = ChatGroq(
    model="llama3-8b-8192",
    groq_api_key=config("GROQ_API_KEY"),
    temperature=0.3
)

# ---------------------------
# History-Aware Retriever Setup
# ---------------------------
def create_history_aware_retriever(collection_id: str, k: int = 10, score_threshold: float = 0.75):
    """Creates a history-aware retriever with dynamic document filtering"""
    vectorstore = Qdrant(
        client=qdrant_client,
        collection_name=collection_id,
        embeddings=embeddings
    )
    
    # 1. History rewrite prompt
    history_prompt = ChatPromptTemplate.from_messages([
        ("system", "Given the chat history and latest user question, "
                  "rephrase the question to be a standalone query. "
                  "Only output the rewritten question, nothing else."),
        MessagesPlaceholder("chat_history"),
        ("human", "{question}")
    ])
    
    # 2. Create history-aware retriever
    history_aware_retriever = create_history_aware_retriever(
        llm=model,
        retriever=vectorstore.as_retriever(search_kwargs={"k": k}),
        prompt=history_prompt
    )
    
    # 3. Custom retriever with score filtering
    async def filtered_retriever(inputs: dict) -> list:
        standalone_question = inputs["standalone_question"]
        
        # Get results with scores
        results = vectorstore.similarity_search_with_score(
            query=standalone_question,
            k=k
        )
        
        # Filter by score threshold (higher = better in Qdrant)
        filtered_docs = [
            doc for doc, score in results 
            if score >= score_threshold
        ]
        
        return filtered_docs
    
    return history_aware_retriever, filtered_retriever

# ---------------------------
# Adaptive Chain Selection
# ---------------------------
def get_adaptive_chain():
    """Creates a chain that dynamically selects the best approach"""
    # Final answer prompt template
    qa_prompt = ChatPromptTemplate.from_messages([
        ("system", "You are an AI assistant answering questions based on the provided context and conversation history. "
                  "Follow these guidelines:\n"
                  "1. Answer concisely in markdown format\n"
                  "2. Use bullet points when listing items\n"
                  "3. Maintain context from previous messages if needed\n"
                  "4. If you don't know the answer, say so"),
        ("system", "Context:\n{context}"),
        MessagesPlaceholder("history"),
        ("human", "{question}")
    ])
    
    # Stuff chain (for short contexts)
    stuff_chain = create_stuff_documents_chain(
        llm=model,
        prompt=PromptTemplate.from_template(
            "Combine these relevant documents into a concise context:\n\n{context}\n\n"
            "Question: {question}\n\n"
            "Concise Context:"
        ),
        document_variable_name="context"
    )
    
    # Map-Reduce chain (for summarization requests)
    map_prompt = PromptTemplate.from_template(
        "Extract ONLY the most relevant information from this document for the question:\n\n"
        "Document:\n{context}\n\n"
        "Question: {question}\n\n"
        "Relevant Information:"
    )
    reduce_prompt = PromptTemplate.from_template(
        "Combine these extracted points into a single concise context:\n\n{context}\n\n"
        "Question: {question}\n\n"
        "Concise Context:"
    )
    map_reduce_chain = create_map_reduce_documents_chain(
        llm=model,
        map_prompt=map_prompt,
        reduce_prompt=reduce_prompt,
        document_variable_name="context"
    )
    
    # Refine chain (for complex contexts)
    refine_initial_prompt = PromptTemplate.from_template(
        "Create an initial context from the first document:\n\n{context}\n\n"
        "Question: {question}\n\n"
        "Initial Context:"
    )
    refine_prompt = PromptTemplate.from_template(
        "Update this context with new information:\n\nExisting Context:\n{existing_context}\n\n"
        "New Document:\n{context}\n\n"
        "Question: {question}\n\n"
        "Updated Context:"
    )
    refine_chain = create_refine_documents_chain(
        llm=model,
        initial_prompt=refine_initial_prompt,
        refine_prompt=refine_prompt,
        document_variable_name="context"
    )
    
    # Adaptive selector
    def choose_chain(docs: list, question: str):
        total_chars = sum(len(doc.page_content) for doc in docs)
        k = len(docs)
        
        # Condition 1: Use Stuff for short contexts
        if k <= 3 and total_chars < 2000:
            return stuff_chain
        
        # Condition 2: Use MapReduce for summarization requests
        summary_keywords = ["summarize", "overview", "main points", "brief", "in summary"]
        if any(keyword in question.lower() for keyword in summary_keywords):
            return map_reduce_chain
        
        # Default: Use Refine for complex contexts
        return refine_chain
    
    # Main processing chain
    return (
        {
            # Step 1: Rewrite question with history
            "standalone_question": itemgetter("question") | itemgetter("history") | create_history_aware_retriever,
            
            # Step 2: Retrieve filtered documents
            "filtered_docs": {
                "standalone_question": lambda x: x["standalone_question"]
            } | RunnableLambda(lambda inputs: filtered_retriever(inputs)),
            
            # Pass through original inputs
            "original_question": itemgetter("question"),
            "history": itemgetter("history")
        }
        | {
            # Step 3: Choose appropriate chain
            "context": {
                "docs": itemgetter("filtered_docs"),
                "question": itemgetter("original_question")
            } | RunnableLambda(lambda inputs: choose_chain(**inputs).ainvoke({
                "input_documents": inputs["docs"],
                "question": inputs["question"]
            })),
            
            # Pass through for final answer
            "history": itemgetter("history"),
            "question": itemgetter("standalone_question")
        }
        | qa_prompt
        | model
        | StrOutputParser()
    )

# ---------------------------
# Chat History Management
# ---------------------------
class ChatHistoryManager:
    def __init__(self):
        self.sessions = {}
    
    def get_history(self, session_id: str) -> List[BaseMessage]:
        if session_id not in self.sessions:
            self.sessions[session_id] = []
        return self.sessions[session_id]
    
    def add_message(self, session_id: str, role: str, content: str):
        history = self.get_history(session_id)
        if role == "user":
            history.append(HumanMessage(content=content))
        else:
            history.append(AIMessage(content=content))
        # Keep last 5 exchanges to save tokens
        self.sessions[session_id] = history[-10:]

# Global history manager
history_manager = ChatHistoryManager()

# ---------------------------
# Main RAG Pipeline
# ---------------------------
async def async_get_answer_and_docs(
    question: str,
    collection_id: str,
    session_id: str,
    k: int = 10,
    score_threshold: float = 0.75
):
    """
    Main RAG pipeline with history awareness and adaptive chain selection
    
    Args:
        question: Current user question
        collection_id: Collection ID to search
        session_id: Unique session identifier
        k: Number of documents to retrieve initially
        score_threshold: Minimum similarity score (0-1)
    """
    # Get conversation history
    history = history_manager.get_history(session_id)
    
    # Create adaptive chain for this collection
    chain = get_adaptive_chain(collection_id, k, score_threshold)
    
    # Prepare inputs
    inputs = {
        "question": question,
        "history": history
    }
    
    # Yield retrieved documents first
    standalone_question = await chain.input_schema.ainvoke(inputs)["standalone_question"]
    filtered_docs = await chain.input_schema.ainvoke(inputs)["filtered_docs"]
    
    yield {
        "event_type": "on_retriever_end",
        "content": {
            "documents": [doc.page_content for doc in filtered_docs],
            "metadata": [doc.metadata for doc in filtered_docs],
            "standalone_question": standalone_question
        }
    }
    
    # Stream final answer
    try:
        async for chunk in chain.astream(inputs):
            yield {
                "event_type": "on_chat_model_stream",
                "content": chunk
            }
    except Exception as e:
        yield {
            "event_type": "on_error",
            "content": f"Streaming error: {str(e)}"
        }
    finally:
        yield {"event_type": "done"}
        
    # Update history
    history_manager.add_message(session_id, "user", question)
    history_manager.add_message(session_id, "assistant", chunk)

# ---------------------------
# Collection Management
# ---------------------------
def create_collection(collection_id: str):
    """Creates a new Qdrant collection with the specified ID"""
    try:
        if qdrant_client.collection_exists(collection_name=collection_id):
            return f"Collection {collection_id} already exists"
        
        qdrant_client.create_collection(
            collection_name=collection_id,
            vectors_config=models.VectorParams(
                size=384,
                distance=models.Distance.COSINE
            )
        )
        return f"Collection {collection_id} created successfully"
    except Exception as e:
        return f"Error creating collection: {str(e)}"

def get_vector_store(collection_id: str):
    """Returns a vector store instance for the specified collection"""
    return Qdrant(
        client=qdrant_client,
        collection_name=collection_id,
        embeddings=embeddings
    )