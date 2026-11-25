from collections.abc import Iterator, Sequence


class Polynomial:
    def __init__(self, coeffs: Sequence[int]):
        c = list(coeffs)
        while len(c) > 1 and c[-1] == 0:
            c.pop()
        self.coef = c or [0]

    def __mul__(self, other: "Polynomial") -> "Polynomial":
        result = [0] * (len(self.coef) + len(other.coef) - 1)
        for i, a in enumerate(self.coef):
            for j, b in enumerate(other.coef):
                result[i + j] += a * b
        return Polynomial(result)

    def __len__(self) -> int:
        return len(self.coef)

    def __iter__(self) -> Iterator[int]:
        return iter(self.coef)

    def __getitem__(self, i: int) -> int:
        return self.coef[i]

    def __setitem__(self, key, value):
        self.coef[key] = value
