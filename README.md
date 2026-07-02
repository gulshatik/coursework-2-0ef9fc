# LangGraph Code Review Agent with Reflection

This project implements a LangGraph agent that performs code reviews on Python functions. It uses a reflection mechanism where a critic evaluates the review based on specific criteria, and if needed, the review is iteratively refined.

## Features

- **Code Review Generation**: An initial draft review is generated for a given Python code snippet.
- **Critic Evaluation**: A critic LLM evaluates the review based on four criteria: PEP8, type hints, edge cases, and naming conventions, assigning scores (0-10) to each.
- **Weakest Criterion Identification**: The critic identifies the criterion with the lowest score, indicating the area most in need of improvement.
- **Iterative Refinement**: If the critic's verdict is "needs_revision" and the maximum number of rounds has not been reached, the review is rewritten to specifically address the weakest criterion.
- **Max Rounds Limit**: The refinement process is limited by `max_rounds` (default 2).
- **Structured Output**: The critic uses Pydantic models for structured output, ensuring consistent data for scores and verdicts.

## Stack

- Python 3.10+
- `langgraph`
- `langchain-openai` (configured to use `llm.brojs.ru` for OpenAI-compatible API)
- `python-dotenv`
- `rich` for enhanced console output

## Setup

1.  **Clone the repository (or create the files manually):**
    ```bash
    # Assuming you have the files main.py, requirements.txt, and README.md
    # in a directory named `langgraph-code-review`
    mkdir langgraph-code-review
    cd langgraph-code-review
    # Copy main.py, requirements.txt, README.md into this directory
    ```

2.  **Create a virtual environment and activate it:**
    ```bash
    python -m venv venv
    # On Windows:
    .\venv\Scripts\activate
    # On macOS/Linux:
    source venv/bin/activate
    ```

3.  **Install dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

4.  **Configure API Key:**
    Create a `.env` file in the project root directory and add your `BROJS_PAT_TOKEN` (or `OPENAI_API_KEY` if using OpenAI directly):
    ```
    BROJS_PAT_TOKEN=your_api_key_here
    ```
    Replace `your_api_key_here` with your actual API key.

## Usage

To run the code review agent, simply execute the `main.py` script:

```bash
python main.py
```

The script will:
1.  Define an example Python function for review.
2.  Generate an initial draft review.
3.  Pass the review to a critic for scoring and verdict.
4.  If needed, rewrite the review focusing on the weakest criterion.
5.  Repeat the reflection and rewrite steps up to `max_rounds`.
6.  Print the final review, scores, and verdict.

## Example Output (Illustrative)

```
--- Starting Code Review for: ---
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

--- Draft Review Node ---
Initial Draft Review:
1.  **Missing Type Hints**: Add type hints to function signatures for better readability and maintainability.
2.  **Docstrings**: Add comprehensive docstrings to explain function purpose, arguments, and return values.
3.  **Edge Case (calculate_average)**: The `calculate_average` function will raise a `ZeroDivisionError` if `numbers_list` is empty. Consider handling this.
4.  **Naming**: `numbers_list` is a bit redundant; `numbers` or `data` might be clearer.
5.  **PEP8**: Ensure consistent spacing and line lengths.

--- Reflect Node (Critic) ---
Critic Scores: {'pep8': 6, 'type_hints': 4, 'edge_cases': 7, 'naming': 6}
Weakest Criterion: type_hints
Verdict: needs_revision

--- Verdict: Needs Revision. Continuing to rewrite. (Round 0/2) ---

--- Rewrite Node ---
Revised Draft Review (Round 1):
1.  **Crucial: Add Type Hints**: The most significant area for improvement is the complete lack of type hints. Explicitly define the types for `arr` and `numbers_list` (e.g., `list[int]`), and their return types. This greatly enhances code readability, enables static analysis, and prevents common errors.
2.  **Docstrings**: Add comprehensive docstrings to explain function purpose, arguments, and return values for both `sort_numbers` and `calculate_average`.
3.  **Handle Edge Case (calculate_average)**: The `calculate_average` function will raise a `ZeroDivisionError` if `numbers_list` is empty. Implement a check to return 0 or raise a more specific error in this scenario.
4.  **Naming**: Consider more concise names like `numbers` instead of `numbers_list` for clarity.
5.  **PEP8 Compliance**: Review for consistent spacing, line lengths, and other PEP8 guidelines to improve code style.

--- Reflect Node (Critic) ---
Critic Scores: {'pep8': 7, 'type_hints': 8, 'edge_cases': 7, 'naming': 7}
Weakest Criterion: pep8
Verdict: ok

--- Verdict: OK. Ending review. ---

--- Final Review Summary ---
Code:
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

Final Draft Review:
1.  **Crucial: Add Type Hints**: The most significant area for improvement is the complete lack of type hints. Explicitly define the types for `arr` and `numbers_list` (e.g., `list[int]`), and their return types. This greatly enhances code readability, enables static analysis, and prevents common errors.
2.  **Docstrings**: Add comprehensive docstrings to explain function purpose, arguments, and return values for both `sort_numbers` and `calculate_average`.
3.  **Handle Edge Case (calculate_average)**: The `calculate_average` function will raise a `ZeroDivisionError` if `numbers_list` is empty. Implement a check to return 0 or raise a more specific error in this scenario.
4.  **Naming**: Consider more concise names like `numbers` instead of `numbers_list` for clarity.
5.  **PEP8 Compliance**: Review for consistent spacing, line lengths, and other PEP8 guidelines to improve code style.

Final Criteria Scores: {'pep8': 7, 'type_hints': 8, 'edge_cases': 7, 'naming': 7}
Final Weakest Criterion: pep8
Final Verdict: ok
Total Rounds: 1
