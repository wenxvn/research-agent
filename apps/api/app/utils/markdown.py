from app.schemas.research import SourceDocument


def format_reference_list(sources: list[SourceDocument]) -> str:
    lines: list[str] = []
    for index, source in enumerate(sources, start=1):
        if source.read_status != "success":
            continue
        lines.append(f"- [来源 {index}: {source.title}]({source.url})")
    if not lines:
        return "- 目前没有成功读取的来源。"
    return "\n".join(lines)
