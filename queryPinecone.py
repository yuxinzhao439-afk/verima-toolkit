import os

from pinecone import Pinecone
from langchain_openai import OpenAIEmbeddings

def queryPinecone(query_text_list,mytop_k=10):
    pinecone_client = Pinecone(
                api_key = os.environ["PINECONE_API_KEY"]
            )
    index = pinecone_client.Index(
                name ='textbooks-pa',
            )

    embedding_model = 'text-embedding-3-large'
    openai_embedding_model = OpenAIEmbeddings(
            model = embedding_model,
            openai_api_key = os.environ["OPENAI_API_KEY"],
            request_timeout=30,
        )
    ans = []
    for i in range(len(query_text_list)):
        query_text1 = query_text_list[i]
        print(f"Query {i+1}: {query_text1}")
        query_embedding = openai_embedding_model.embed_query(query_text1)
        retrieved_results = index.query(
                        vector = query_embedding,
                        top_k = mytop_k,
                        include_values = False,
                        include_metadata = True,
                        namespace="textbooks",
                        _request_timeout=(5, 20)
                    )['matches']

        for i, result in enumerate(retrieved_results):
            print(result['metadata'])
            print("-----")
            ans.append(result['metadata'])
    return ans

if __name__ == "__main__":
    queries = [{'topic': ['Verilog', 'Digital Design'], 'question': ['Simple Verilog module basics']}, {'topic': ['Verilog', 'Logic Modules'], 'question': ['How to design a Verilog module with constant output']}, {'topic': ['Verilog', 'Output Logic'], 'question': ['Always low output in Verilog design example']}, {'topic': ['Verilog', 'Syntax and Semantics'], 'question': ['Verilog code for always-low output logic module']}, {'topic': ['Digital Design', 'Best Practices'], 'question': ['Designing a simple Verilog module with LOW output using good practices']}]
    q = queryPinecone(queries, 10)
