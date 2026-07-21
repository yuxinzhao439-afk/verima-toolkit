from __future__ import annotations

class InitialGenerationAgent:
    def run(
        self,
        *,
        spec: str,
        model: str,
        knowledge_docs: str = "",
        reflection_prompt: str = "",
        insights: str = "",
        fixed_context: str = "",
    ) -> tuple[str, str]:
        prompt = f"""
Please write a verilog code that meets the following design description:
{spec}
"""
        if fixed_context:
            prompt += f"""
The following compile-time verification contract is authoritative:
{fixed_context}
"""
        if knowledge_docs:
            prompt += f"""
I have the following relevant knowledge documents to help me design the verilog code:
{knowledge_docs}
"""
        prompt = insights + reflection_prompt + "\n" + prompt
        from utils import askLLM

        return askLLM(prompt, model), prompt
