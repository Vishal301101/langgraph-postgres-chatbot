from langchain_core.tools import tool


@tool(description="Evaluate a basic arithmetic expression, e.g. '23 * 7 + 1'.")
def calculator(expression: str) -> str:
    try:
        return str(eval(expression, {"__builtins__": {}}))
    except Exception as e:
        return f"Error: {e}"


tools = [calculator]