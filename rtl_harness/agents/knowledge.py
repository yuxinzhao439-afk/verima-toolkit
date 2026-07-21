from __future__ import annotations

class KnowledgeAgent:
    def should_use(self, spec: str, *, force: bool = False) -> bool:
        from rag_gate import should_use_knowledge

        return should_use_knowledge(spec, force=force)

    def retrieve_for_generation(
        self,
        *,
        spec: str,
        model: str,
        reflection_prompt: str = "",
        insights: str = "",
    ) -> tuple[str, str, str]:
        query_prompt = insights + reflection_prompt + f"""
I want to design a verilog code that meets the following specifications:
{spec}
I have an knowledge agent that can help me find relevant knowledge documents about verilog design from a knowledge base.
Please help me to write a query to ask the knowledge agent to get relevant knowledge documents to help me design the verilog code.
First analyze the specifications and then output the query text in a code block.
Example
```text
I want to design a 4-bit counter that increments on each positive clock edge and resets to zero when it reaches a count of 9 or receives an external reset signal. How can I achieve this?
```
"""
        import knowledge
        from utils import askLLM, extract_code

        answer = askLLM(query_prompt, model)
        query_blocks = extract_code(answer)
        query_text = query_blocks[0] if query_blocks else answer
        if not query_text.strip():
            query_text = spec[:2000] or "Verilog RTL design implementation"
        try:
            docs = knowledge.getKnowledge(query_text, mymodel=model, mytop_k=5)
        except Exception as exc:  # noqa: BLE001 - knowledge is optional context
            print(f"[Knowledge fallback] retrieval failed: {type(exc).__name__}: {exc}")
            docs = ""
        if not docs:
            docs = ""
        return docs, query_text, query_prompt
