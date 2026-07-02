import os
from typing import TypedDict, Literal, Annotated
from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, END
from rich.console import Console

# Load environment variables
load_dotenv()
load_dotenv(os.path.join(os.path.dirname(__file__), '..', '..', 'ai-agent-coursework', '.env'))
load_dotenv(r'C:\Users\Гульшат\ai-agent-coursework\.env')

# Initialize Rich Console
console = Console()

# --- Configuration ---
# Use BROJS_PAT_TOKEN for OpenAI compatible API
llm = ChatOpenAI(
    base_url="https://llm.brojs.ru/v1",
    api_key=os.getenv("BROJS_PAT_TOKEN"),
    model="openai/gpt-oss-20b",
    temperature=0.1,
)

# --- State Definition ---
class CodeReviewState(TypedDict):
    code: str
    draft_review: str
    criteria_scores: dict[str, int]  # {"pep8": 0-10, "type_hints": ..., "edge_cases": ..., "naming": ...}
    weakest_criterion: str
    verdict: Literal["ok", "needs_revision"]
    round: int
    max_rounds: int

# --- Pydantic Models for Structured Output ---
class ReviewScores(BaseModel):
    pep8: Annotated[int, Field(ge=0, le=10, description="Score for PEP8 compliance (0-10)")]
    type_hints: Annotated[int, Field(ge=0, le=10, description="Score for type hint usage and correctness (0-10)")]
    edge_cases: Annotated[int, Field(ge=0, le=10, description="Score for handling of edge cases (0-10)")]
    naming: Annotated[int, Field(ge=0, le=10, description="Score for variable, function, and class naming conventions (0-10)")]
    weakest_criterion: Annotated[
        Literal["pep8", "type_hints", "edge_cases", "naming"],
        Field(description="The criterion with the lowest score, indicating the area most in need of improvement.")
    ]
    verdict: Annotated[
        Literal["ok", "needs_revision"],
        Field(description="Overall verdict: 'ok' if all scores are 7 or higher, otherwise 'needs_revision'.")
    ]

# --- Nodes ---

def draft_review_node(state: CodeReviewState) -> dict:
    """
    Generates an initial code review for the given code.
    """
    console.print("\n[bold blue]--- Draft Review Node ---[/bold blue]")
    code = state["code"]
    prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "You are an expert Python code reviewer. Provide a concise code review "
                "with 3-6 actionable points for improvement and positive feedback. "
                "Focus on general best practices, readability, and potential issues."
            ),
            ("user", "Review the following Python code:\n```python\n{code}\n```"),
        ]
    )
    chain = prompt | llm
    response = chain.invoke({"code": code})
    draft_review = response.content
    console.print(f"[green]Initial Draft Review:[/green]\n{draft_review}")
    return {"draft_review": draft_review}

def reflect_node(state: CodeReviewState) -> dict:
    """
    Acts as a critic, scoring the code review based on specific criteria
    and determining if a revision is needed.
    """
    console.print("\n[bold blue]--- Reflect Node (Critic) ---[/bold blue]")
    code = state["code"]
    draft_review = state["draft_review"]

    prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "You are a critical code review evaluator. Your task is to assess a given Python code "
                "and its current review based on four specific criteria: PEP8 compliance, "
                "type hint usage, handling of edge cases, and naming conventions. "
                "Provide a score from 0 to 10 for each criterion. "
                "Identify the single weakest criterion (the one with the lowest score). "
                "Finally, give a verdict: 'ok' if all scores are 7 or higher, otherwise 'needs_revision'.\n"
                "Respond ONLY with the structured JSON output."
            ),
            ("user",
             "Here is the Python code:\n```python\n{code}\n```\n\n"
             "Here is the current code review:\n{draft_review}\n\n"
             "Please provide your assessment based on the criteria."
            ),
        ]
    )
    chain = prompt | llm.with_structured_output(ReviewScores)
    response: ReviewScores = chain.invoke({"code": code, "draft_review": draft_review})

    criteria_scores = {
        "pep8": response.pep8,
        "type_hints": response.type_hints,
        "edge_cases": response.edge_cases,
        "naming": response.naming,
    }
    weakest_criterion = response.weakest_criterion
    verdict = response.verdict

    console.print(f"[yellow]Critic Scores:[/yellow] {criteria_scores}")
    console.print(f"[yellow]Weakest Criterion:[/yellow] {weakest_criterion}")
    console.print(f"[yellow]Verdict:[/yellow] {verdict}")

    return {
        "criteria_scores": criteria_scores,
        "weakest_criterion": weakest_criterion,
        "verdict": verdict,
    }

def rewrite_node(state: CodeReviewState) -> dict:
    """
    Rewrites a specific section of the code review, focusing on the weakest criterion.
    Increments the round counter.
    """
    console.print("\n[bold blue]--- Rewrite Node ---[/bold blue]")
    code = state["code"]
    draft_review = state["draft_review"]
    weakest_criterion = state["weakest_criterion"]
    current_round = state["round"]

    prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "You are an expert Python code reviewer. Your task is to improve an existing code review. "
                "The current review has been identified as weak in the '{weakest_criterion}' aspect. "
                "Please rewrite or significantly enhance the part of the review that addresses '{weakest_criterion}'. "
                "Ensure the revised review provides more specific, actionable, and detailed feedback "
                "related to this weakest point. Keep the overall review concise (3-6 points total), "
                "integrating the improved section seamlessly. "
                "Return the complete, revised code review."
            ),
            ("user",
             "Here is the Python code:\n```python\n{code}\n```\n\n"
             "Here is the current code review:\n{draft_review}\n\n"
             "The weakest point identified is: '{weakest_criterion}'. "
             "Please revise the review, focusing on strengthening this aspect."
            ),
        ]
    )
    chain = prompt | llm
    response = chain.invoke({"code": code, "draft_review": draft_review, "weakest_criterion": weakest_criterion})
    revised_review = response.content
    console.print(f"[magenta]Revised Draft Review (Round {current_round + 1}):[/magenta]\n{revised_review}")

    return {
        "draft_review": revised_review,
        "round": current_round + 1,
    }

# --- Conditional Edge ---
def should_continue(state: CodeReviewState) -> str:
    """
    Determines whether to continue the review process or end it.
    """
    if state["verdict"] == "ok":
        console.print("\n[bold green]--- Verdict: OK. Ending review. ---[/bold green]")
        return "end"
    if state["round"] >= state["max_rounds"]:
        console.print(f"\n[bold red]--- Max rounds ({state['max_rounds']}) reached. Ending review. ---[/bold red]")
        return "end"
    console.print(f"\n[bold yellow]--- Verdict: Needs Revision. Continuing to rewrite. (Round {state['round']}/{state['max_rounds']}) ---[/bold yellow]")
    return "continue"

# --- Graph Definition ---
def build_graph():
    workflow = StateGraph(CodeReviewState)

    # Add nodes
    workflow.add_node("draft_review", draft_review_node)
    workflow.add_node("reflect", reflect_node)
    workflow.add_node("rewrite", rewrite_node)

    # Set entry point
    workflow.set_entry_point("draft_review")

    # Add edges
    workflow.add_edge("draft_review", "reflect")
    workflow.add_edge("rewrite", "reflect")

    # Add conditional edge from reflect
    workflow.add_conditional_edges(
        "reflect",
        should_continue,
        {
            "continue": "rewrite",
            "end": END,
        },
    )

    return workflow.compile()

# --- Demo ---
if __name__ == "__main__":
    # Example code to review
    example_code = """
def sort_numbers(arr):
    # This function sorts a list of numbers.
    if not arr:
        return []
    return sorted(arr)

def calculate_average(numbers_list):
    total = 0
    for num in numbers_list:
        total += num
    return total / len(numbers_list)
"""

    # Build the graph
    app = build_graph()

    console.print(f"\n[bold cyan]--- Starting Code Review for: ---[/bold cyan]\n[italic]{example_code}[/italic]\n")

    # Initial state
    initial_state: CodeReviewState = {
        "code": example_code,
        "draft_review": "",
        "criteria_scores": {},
        "weakest_criterion": "",
        "verdict": "needs_revision",  # Start with needs_revision to ensure first reflect runs
        "round": 0,
        "max_rounds": 1,
    }

    final_state = None
    # The stream method yields a dictionary for each step,
    # where the key is the node name and the value is the state update.
    # We need to accumulate these updates to get the final state.
    current_state = initial_state
    for s in app.stream(initial_state):
        for key, value in s.items():
            if key != "__end__": # __end__ is a special key indicating the final state
                current_state.update(value)
        console.print(f"\n[bold yellow]Current State after step:[/bold yellow] {s}")
        # If the graph ends, the last item in the stream will contain the final state under '__end__'
        if "__end__" in s:
            final_state = s["__end__"]
            break # Exit loop once the graph has ended


    if final_state:
        console.print("\n[bold green]--- Final Review Summary ---[/bold green]")
        console.print(f"[bold]Code:[/bold]\n{final_state['code']}")
        console.print(f"\n[bold]Final Draft Review:[/bold]\n{final_state['draft_review']}")
        console.print(f"\n[bold]Final Criteria Scores:[/bold] {final_state['criteria_scores']}")
        console.print(f"[bold]Final Weakest Criterion:[/bold] {final_state['weakest_criterion']}")
        console.print(f"[bold]Final Verdict:[/bold] {final_state['verdict']}")
        console.print(f"[bold]Total Rounds:[/bold] {final_state['round']}")
