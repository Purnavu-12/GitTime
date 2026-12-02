from pathlib import PurePosixPath

from gittime_e2.facts import LanguageId


def language_for_path(path: str) -> LanguageId | None:
    normalised = path.replace("\\", "/").casefold()
    if normalised.endswith(".d.ts"):
        return None
    suffix = PurePosixPath(normalised).suffix
    if suffix == ".py":
        return "python"
    if suffix in {".js", ".mjs", ".cjs", ".jsx"}:
        return "javascript"
    if suffix in {".ts", ".mts", ".cts"}:
        return "typescript"
    if suffix == ".tsx":
        return "tsx"
    return None


def module_name(path: str, language: LanguageId) -> str:
    value = path.replace("\\", "/")
    endings = (".d.ts", ".tsx", ".mts", ".cts", ".ts", ".mjs", ".cjs", ".jsx", ".js", ".py")
    for ending in endings:
        if value.casefold().endswith(ending):
            value = value[: -len(ending)]
            break
    if language == "python" and value.endswith("/__init__"):
        value = value[: -len("/__init__")]
    return value.strip("/").replace("/", ".") or "<root>"
