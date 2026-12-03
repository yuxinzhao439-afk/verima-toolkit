The design description is:
{spec}

Now I have the following Verilog code based on the description:
```verilog
{refine_code}
```

{knowledge_section}

{syntax_section}

[Instructions]
1. Check if the Verilog code meets the module name and port requirements specified in the design description. If not, refine the code to satisfy these requirements.
2. Only make necessary small adjustments to the code, such as adding minor structures, without altering the main architecture.
3. Return the complete refined Verilog module in a code block.

[Constraint]
- Please use the standard Verilog-2005 construct only. Do not use any SystemVerilog constructs such as logic, always_ff, always_comb, int in for-loop headers, typedef, enum, struct, or interface. Declare loop variables as integer before the always block. Use reg for procedurally assigned signals and wire for continuous assignments. The code must be parseable by PyVerilog.
- Use ASCII characters only.
- Do not declare reg, wire, integer, or any variable inside always blocks or procedural blocks. Declare all signals at module scope before any always block.
- Do not use SystemVerilog enum or typedef. For FSMs, define states using parameter constants and declare state registers as reg vectors, e.g. `parameter IDLE = 2'b00; reg [1:0] state, next_state;`.
