class SymbolAnalysisError(RuntimeError):
    """Base error for deterministic E2 analysis."""


class UnsupportedLanguage(SymbolAnalysisError):
    pass


class GrammarQueryError(SymbolAnalysisError):
    pass
