from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class RedactedApiKey:
    """A financial credential that cannot reveal itself through logs or traces."""

    _value: str
    provider: str

    @property
    def reveal_for_provider_call(self) -> str:
        return self._value

    @property
    def last_four(self) -> str:
        return self._value[-4:] if len(self._value) >= 4 else "****"

    def __repr__(self) -> str:
        return f"<ApiKey provider={self.provider!r} ****{self.last_four}>"

    __str__ = __repr__
