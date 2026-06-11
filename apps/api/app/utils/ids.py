from uuid import uuid4


def new_run_id() -> str:
    return f"run_{uuid4().hex[:16]}"


def new_source_id() -> str:
    return f"src_{uuid4().hex[:12]}"
