import re


COMPLEX_KEYWORDS = (
    "clk",
    "clock",
    "reset",
    "posedge",
    "negedge",
    "state",
    "fsm",
    "transition",
    "counter",
    "timer",
    "calendar",
    "memory",
    "ram",
    "fifo",
    "lfsr",
    "multiply",
    "multiplier",
    "divide",
    "divider",
    "sequence",
    "previous",
    "cycle",
    "shift register",
    "serial",
    "parallel",
)


def estimate_port_count(spec: str) -> int:
    ports = set()
    for match in re.finditer(
        r"\b(?:input|output|inout)\b\s+(?:wire|reg)?\s*(?:\[[^\]]+\])?\s*([^;\n]+)",
        spec,
    ):
        declaration = match.group(1).split("//", 1)[0]
        for name in re.findall(r"\b[A-Za-z_][A-Za-z0-9_$]*\b", declaration):
            if name not in {"wire", "reg", "signed", "unsigned"}:
                ports.add(name)
    return len(ports)


def count_bus_ranges(spec: str) -> int:
    return len(re.findall(r"\[[^\]]+:[^\]]+\]", spec))


def is_clearly_simple(spec: str) -> bool:
    text = spec.lower()
    if any(keyword in text for keyword in COMPLEX_KEYWORDS):
        return False
    if len(spec) > 1200:
        return False
    if estimate_port_count(spec) > 6:
        return False
    if count_bus_ranges(spec) > 2:
        return False
    return True


def should_use_knowledge(spec: str, force: bool = False) -> bool:
    if force:
        return True
    return not is_clearly_simple(spec)
