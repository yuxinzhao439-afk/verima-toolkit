
from utils import askLLM

def get_insight(history,mymodel):
    prompt=history + "\n You have successfully completed the design task. The above is the entire chat history of the design process. In a few sentences, give an insight observation you find in this design process which could be used to guide another verilog design under a different specification requirement. Use complete sentences."
    feedback = askLLM(prompt,mymodel)
    return feedback
