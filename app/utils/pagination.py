from dataclasses import dataclass


@dataclass(frozen=True)
class Page:
    page: int
    per_page: int = 5

    @property
    def offset(self) -> int:
        return max(self.page, 0) * self.per_page

    def has_previous(self) -> bool:
        return self.page > 0

    def has_next(self, total: int) -> bool:
        return self.offset + self.per_page < total
