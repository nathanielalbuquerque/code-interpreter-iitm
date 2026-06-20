import json
import os
import sys
import re
import traceback
from io import StringIO
from typing import List

def analyze_error_with_ai(
code: str,
traceback_text: str,
) -> List[int]:
lines = []

```
for match in re.finditer(
    r'line (\d+)',
    traceback_text
):
    lines.append(int(match.group(1)))

return sorted(set(lines))
```


from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from openai import OpenAI
from pydantic import BaseModel


app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class CodeRequest(BaseModel):
    code: str


class CodeResponse(BaseModel):
    error: List[int]
    result: str


client = OpenAI(
    api_key=os.environ.get("AIPIPE_TOKEN"),
    base_url="https://aipipe.org/openrouter/v1",
)


def execute_python_code(code: str) -> dict:
    """
    Execute Python code and capture stdout.
    Returns exact output or traceback.
    """
    old_stdout = sys.stdout
    sys.stdout = StringIO()

    try:
        exec(code, {"name": "main"})

        output = sys.stdout.getvalue()

        return {
            "success": True,
            "output": output,
        }

    except Exception:
        output = traceback.format_exc()

        return {
            "success": False,
            "output": output,
        }

    finally:
        sys.stdout = old_stdout

def analyze_error_with_ai(
code: str,
traceback_text: str,
) -> List[int]:
lines = []

```
for match in re.finditer(
    r'line (\d+)',
    traceback_text
):
    lines.append(int(match.group(1)))

return sorted(set(lines))

    """
    Use AI Pipe + Gemini to identify error line numbers.
    """

    prompt = f"""
Analyze this Python code and traceback.

CODE:
{code}

TRACEBACK:
{traceback_text}

Return JSON only in this format:

{{
  "error_lines": [3]
}}

Return only the line numbers where the error occurred.
"""

    try:
        response = client.chat.completions.create(
            model="google/gemini-2.0-flash-lite-001",
            messages=[
                {
                    "role": "user",
                    "content": prompt,
                }
            ],
            response_format={"type": "json_object"},
        )

        content = response.choices[0].message.content

        parsed = json.loads(content)

        return parsed.get("error_lines", [])

    except Exception:
        return []


@app.get("/")
def root():
    return {"status": "ok"}


@app.post(
    "/code-interpreter",
    response_model=CodeResponse,
)
def code_interpreter(
    request: CodeRequest,
):
    execution = execute_python_code(
        request.code
    )

    if execution["success"]:
        return CodeResponse(
            error=[],
            result=execution["output"],
        )

    error_lines = analyze_error_with_ai(
        request.code,
        execution["output"],
    )

    return CodeResponse(
        error=error_lines,
        result=execution["output"],
    )
