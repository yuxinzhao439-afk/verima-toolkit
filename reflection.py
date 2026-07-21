from utils import askLLM
import knowledge


def get_reflection(history,mymodel, log):
    first_prompt = f"""
You failed to complete the design task in this trial.

Syntax and Functional log: {log}

A knowledge agent can help you retrieve relevant Verilog design documentation from the knowledge base. 
Write a query to request documentation to assist you in fixing the syntax or functional errors. 
To interact with the agent, first analyze the error messages, then output your query in a code block. 
You do not need to fix the errors yourself now—only retrieve the relevant documentation.

Example
```text
How to avoid the function error "No top level modules, and no -s option., Failed"?
```
"""
    print("First query:")
    # log.write("First query:\n" + prompt + "\n")
    print(first_prompt)
    first_query = askLLM(first_prompt, mymodel)
    print("First query result:")
    print(first_query)
    # log.write("First query result:\n" + first_query + "\n")

    query_text_list = knowledge.extract_code(first_query)
    print("Extracted query text list:")
    print(query_text_list)
    # log.write("Extracted query text list:\n" + str(query_text_list) + "\n")
    knowledge_results = knowledge.getKnowledge(query_text_list, mymodel, mytop_k=5)

    prompt=history + (f"""
    \n You were unsuccessful in completing the design task in this trial. 
    The above is the entire chat history of the design process in this agent.
    Please act as a professional verilog designer. In a few sentences, diagnose the most likely cause of this failure to help avoid repeating the same error in the next iteration. Use complete sentences.
    The following relevant knowledge documents are retrieved to help to design the verilog code:
{knowledge_results}
    Note that the next trial will start from verilog selection with this reflection.
    Please focus on the verilog level and include the current verilog code because the next trial will not know the verilog code used in this trial.
""")

    feedback = askLLM(prompt, mymodel)
    return feedback
