from pydantic import BaseModel

SAFE_FAILURE = "That didn’t go through. Try again."


class ErrorDetail(BaseModel):
    detail: str
