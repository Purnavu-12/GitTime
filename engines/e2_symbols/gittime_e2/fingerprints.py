import hashlib
from collections.abc import Iterable

SHINGLE_SIZE = 5
MINHASH_SIZE = 64
SHORT_BODY_TOKEN_FLOOR = 12


def digest(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def make_shingles(tokens: tuple[str, ...], size: int = SHINGLE_SIZE) -> frozenset[str]:
    if len(tokens) < size:
        return frozenset()
    return frozenset(
        "\x1f".join(tokens[index : index + size]) for index in range(len(tokens) - size + 1)
    )


def make_minhash(shingles: Iterable[str], size: int = MINHASH_SIZE) -> tuple[int, ...]:
    values = tuple(shingles)
    if not values:
        return tuple((2**32 - 1) for _ in range(size))
    sketch: list[int] = []
    for seed in range(size):
        prefix = seed.to_bytes(2, "big")
        sketch.append(
            min(
                int.from_bytes(
                    hashlib.blake2s(prefix + value.encode(), digest_size=4).digest(), "big"
                )
                for value in values
            )
        )
    return tuple(sketch)


def exact_jaccard(left: frozenset[str], right: frozenset[str]) -> float:
    if not left and not right:
        return 1.0
    union = left | right
    return len(left & right) / len(union) if union else 0.0


def jaro_winkler(left: str, right: str) -> float:
    if left == right:
        return 1.0
    if not left or not right:
        return 0.0
    match_distance = max(len(left), len(right)) // 2 - 1
    match_distance = max(match_distance, 0)
    left_matches = [False] * len(left)
    right_matches = [False] * len(right)
    matches = 0
    for left_index, character in enumerate(left):
        start = max(0, left_index - match_distance)
        end = min(left_index + match_distance + 1, len(right))
        for right_index in range(start, end):
            if right_matches[right_index] or character != right[right_index]:
                continue
            left_matches[left_index] = True
            right_matches[right_index] = True
            matches += 1
            break
    if matches == 0:
        return 0.0
    right_characters = [right[index] for index, matched in enumerate(right_matches) if matched]
    transpositions = (
        sum(
            left[index] != right_characters[position]
            for position, index in enumerate(i for i, matched in enumerate(left_matches) if matched)
        )
        / 2
    )
    jaro = (matches / len(left) + matches / len(right) + (matches - transpositions) / matches) / 3
    prefix = 0
    for left_character, right_character in zip(left, right, strict=False):
        if left_character != right_character or prefix == 4:
            break
        prefix += 1
    return jaro + prefix * 0.1 * (1 - jaro)
