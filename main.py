import re
import sys
import traceback
from io import StringIO
from typing import List

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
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


def execute_python_code(code: str) -> dict:
    old_stdout = sys.stdout
    sys.stdout = StringIO()

    try:
        exec(code, {"__name__": "__main__"})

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
    """
    Extract error line numbers from traceback.
    """

    matches = re.findall(
        r'File "<string>", line (\d+)',
        traceback_text,
    )

    if matches:
        return [int(matches[-1])]

    matches = re.findall(
        r"line (\d+)",
        traceback_text,
    )

    if matches:
        return [int(matches[-1])]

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
