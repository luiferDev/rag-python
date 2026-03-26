from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_ollama import OllamaEmbeddings, ChatOllama
from langchain_core.runnables import RunnablePassthrough
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.documents import Document
from langchain_pinecone import PineconeVectorStore
from pinecone import Pinecone
import dotenv
import os

dotenv.load_dotenv()

pc = Pinecone(api_key=os.getenv("PINECONE_API_KEY"))
index_name = "rag-index"
index = pc.Index(index_name)

prompt = ChatPromptTemplate.from_template(
    "Answer the question based only on the following context:\n\n{context}\n\nQuestion: {question}"
)

# with open("RAG/garden-cities.txt", "r") as f:
#     data = f.read()

embeddings = OllamaEmbeddings(
    model="snowflake-arctic-embed:latest",
    base_url="http://localhost:11434"
)

# semantic_chunker = SemanticChunker(embeddings, breakpoint_threshold_type="percentile")
# semantic_chunks = semantic_chunker.create_documents([data])

# for semantic_chunk in semantic_chunks:
#     if "which is to be built near the centre" in semantic_chunk.page_content:
#         print(semantic_chunk.page_content)
#         print(len(semantic_chunk.page_content))

#semantic_chunk_vectorstore = FAISS.from_documents(semantic_chunks, embeddings)
vector_store = PineconeVectorStore(embedding=embeddings, index=index)

# Verificar si ya hay documentos en el índice
stats = index.describe_index_stats()

if stats['total_vector_count'] == 0:
    print("⏳ El índice está vacío. Iniciando proceso SEMÁNTICO (esto tardará mucho)...")
    
    with open("RAG/garden-cities.txt", "r") as f:
        data = f.read()

    # Solo creamos el chunker y procesamos si el índice está vacío
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
    chunks = text_splitter.split_text(data)
    semantic_chunks = [Document(page_content=chunk) for chunk in chunks]
    
    print(f"🧠 Segmentación finalizada. Guardando {len(semantic_chunks)} fragmentos en Pinecone...")
    vector_store = PineconeVectorStore.from_documents(
        documents=semantic_chunks, 
        embedding=embeddings, 
        index_name=index_name
    )
else:
    print(f"⚡ Ya existen {stats['total_vector_count']} vectores en Pinecone. Saltando segmentación.")
    vector_store = PineconeVectorStore(index=index, embedding=embeddings)


#semantic_chunk_retriever = semantic_chunk_vectorstore.as_retriever(search_kwargs={"k":1})

retriever = vector_store.as_retriever(search_kwargs={"k":2})

# res = semantic_chunk_retriever.invoke("Where is Garden city?")
# print(res)

llm = ChatOllama(
    model="llama3.2:1b",
    base_url="http://localhost:11434",
    temperature=0.0
)

def format_docs(docs):
    return "\n\n".join(doc.page_content for doc in docs)

semantic_rag_chain = (
    {"context": retriever, "question": RunnablePassthrough()}
    | prompt
    | llm
    | StrOutputParser()
)

print("\n🤖 Generando respuesta...")
response = semantic_rag_chain.invoke("describe the city of Garden")
print("\nResponse:\n", response)