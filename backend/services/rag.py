from langchain_core.prompts.chat import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough, RunnableParallel
from langchain_groq import ChatGroq
from operator import itemgetter

from decouple import config

from services.qdrant_store  import vector_store, qdrant_search


model = ChatGroq(model="llama3-8b-8192", groq_api_key=config("GROQ_API_KEY"))

prompt_template = """
Answer the question based on the context, briefly, in markdown and using bullet points where applicable.

Context: {context}
Question: {question}
Answer:
"""
prompt=ChatPromptTemplate.from_template(prompt_template)

retriver=vector_store.as_retriever()

def create_chain():
    chain=(
        {
            "context":retriver.with_config(top_k=4),
            "question":RunnablePassthrough()
        }|
        RunnableParallel(
            {
                "response":prompt | model ,
                "context":itemgetter("context")
            }
        )        
    )
    return chain

def get_answer_and_docs(question:str):
    chain=create_chain()
    response=chain.invoke(question)
    answer=response["response"].content
    context=response["context"]
    return{
        "answer":answer,
        "context":context
    }

async def async_get_answer_and_docs(question:str):
    chain=create_chain()
    response=chain.invoke(question)
    answer=response["response"].content
    context=response["context"]
    return{
        "answer":answer,
        "context":context
    }

