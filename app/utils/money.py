"""Money is stored as whole paisa. Never use float."""
from decimal import Decimal, InvalidOperation


def to_paisa(text: str) -> int:
    try:
        amount = Decimal(text.replace(",", "").strip() or "0")
        if not 0 <= amount <= 10_000_000 or amount != amount.quantize(Decimal("0.01")):
            raise ValueError
    except (InvalidOperation, ValueError):
        raise ValueError("Enter a valid amount.") from None
    return int(amount * 100)


def rupees(paisa: int) -> str:
    whole, part = divmod(paisa, 100)
    return f"Rs {whole:,}.{part:02d}"