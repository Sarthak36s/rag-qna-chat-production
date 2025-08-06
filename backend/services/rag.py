from langchain_core.prompts.chat import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough, RunnableParallel
from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage
from decouple import config
from services.qdrant_store import qdrant_search




model = ChatGroq(model="llama3-8b-8192", groq_api_key=config("GROQ_API_KEY"))





initial_prompt = """
Answer the question based on the context, in a concise manner, in markdown and using bullet points where applicable.

Context: {context}
Question: {question}
Answer:
"""

prompt_template = ChatPromptTemplate.from_template(initial_prompt)



async def stream_completion(question: str, context: str):
    """
    Streams a completion from the ChatGroq model using LangChain's astream method.
    """



    # 2. Format the final prompt using your template
    # This assumes prompt_template is a Python string.Template object
    # Better approach:
    prompt = prompt_template.format(context=context, question=question)
    # 3. Use the model's .astream() method to get a streaming response
    # We wrap the prompt in a HumanMessage, which is the standard input for chat models
    async for chunk in model.astream(prompt):
        # 4. The 'chunk' object is an AIMessageChunk. Its text content is in the .content attribute.
        # We yield the content of each chunk as it arrives.
        content = chunk.content
        if content:
            yield content


async def async_get_answer_and_docs(question: str):
    docs = qdrant_search(question)
    # To this:
    docs_with_content = [
    {
        "page_content": doc.page_content,
        "metadata": doc.metadata
    }
    for doc in docs
    ]
    yield {
        "event_type": "on_retriever_end",
        "content": [doc["page_content"] for doc in docs_with_content]
    }
    try:
        async for chunk in stream_completion(question,"/n".join([doc["page_content"] for doc in docs_with_content])):
            yield {
                "event_type": "on_chat_model_stream",
                "content": chunk
        }
    except Exception as e:
        # If an error happens, yield a specific error event
        yield {
            "event_type": "on_error",
            "content": f"An error occurred during streaming: {str(e)}"
        }
    
    finally:
        # Ensure the "done" event is always sent
        yield {
            "event_type": "done"
        }

