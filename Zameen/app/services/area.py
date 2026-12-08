from decimal import Decimal


CONVERSION_TO_SQFT = {
    "sq_ft": Decimal("1"),
    "sq_m": Decimal("10.7639"),
    "acre": Decimal("43560"),
    "hectare": Decimal("107639.1"),
    "guntha": Decimal("1089"),
    "cent": Decimal("435.6"),
}


def to_square_feet(value: Decimal, unit: str) -> Decimal:
    try:
        conversion = CONVERSION_TO_SQFT[unit]
    except KeyError as exc:
        raise ValueError(f"unsupported area unit: {unit}") from exc
    return (value * conversion).quantize(Decimal("0.01"))


def mask_phone(phone: str) -> str:
    return "*" * 6 + phone[-4:]
