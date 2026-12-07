import re

CITY_MAP = {
    "dar es salaam": "Dar es Salaam", "dar": "Dar es Salaam", "dsm": "Dar es Salaam",
    "arusha": "Arusha", "mwanza": "Mwanza", "dodoma": "Dodoma",
    "zanzibar": "Zanzibar", "zanzibar city": "Zanzibar",
}

BRANCH_MAP = {
    "dar": "Dar es Salaam", "dsm mikocheni": "Dar es Salaam",
    "arusha": "Arusha", "mwanza": "Mwanza",
}

PAYMENT_MAP = {
    "cash": "cash", "card": "card",
    "mpesa": "mpesa", "m-pesa": "mpesa",
    "tigo pesa": "tigopesa", "tigopesa": "tigopesa",
}

ITEM_ALIASES = {
    "three seater sofa": "3 seater sofa",
}


def clean_text(value):
    """Trim and collapse repeated spaces."""
    return " ".join(str(value).split())


def clean_name(value):
    return clean_text(value).title()


def clean_status(value):
    return clean_text(value).lower()


def clean_city(value):
    key = clean_text(value).lower().replace("-", " ")
    return CITY_MAP.get(key)          # None if we do not recognise it


def clean_branch(value):
    return BRANCH_MAP.get(clean_text(value).lower())


def clean_payment(value):
    return PAYMENT_MAP.get(clean_text(value).lower())


def normalise_item(value):
    """'3-Seater Sofa' and 'three seater sofa' both become '3 seater sofa'."""
    text = clean_text(value).lower().replace("-", " ")
    return ITEM_ALIASES.get(text, text)


def to_number(value):
    """'TSh 1,450,000' -> 1450000.0   '480000.00' -> 480000.0   '' -> None"""
    digits = re.sub(r"[^\d.]", "", str(value))
    return float(digits) if digits else None


def to_whole_number(value):
    """'2' -> 2   '-1' -> -1   'two' -> None"""
    try:
        return int(str(value).strip())
    except ValueError:
        return None


def clean_phone(value):
    """Any Tanzanian format -> +255XXXXXXXXX, or None if it cannot be right."""
    digits = re.sub(r"\D", "", str(value))
    if digits.startswith("0"):
        digits = "255" + digits[1:]
    return "+" + digits if digits.startswith("255") and len(digits) == 12 else None


if __name__ == "__main__":
    assert clean_status("COMPLETED ") == "completed"
    assert clean_city(" Dar-es-Salaam ") == "Dar es Salaam"
    assert clean_city("DSM") == "Dar es Salaam"
    assert clean_city("Zanzibar City") == "Zanzibar"
    assert clean_city("Nairobi") is None
    assert clean_name(" Baraka ALLY ") == "Baraka Ally"
    assert to_number("1,450,000") == 1450000
    assert to_number("TSh 350,000") == 350000
    assert to_number("480000.00") == 480000
    assert to_number("") is None
    assert to_number("N/A") is None
    assert to_whole_number("2") == 2
    assert to_whole_number("-1") == -1
    assert to_whole_number("two") is None
    assert clean_phone("0631632010") == "+255631632010"
    assert clean_phone("+255 686 859 251") == "+255686859251"
    assert clean_phone("072-3711188") == "+255723711188"
    assert clean_phone("12345") is None
    assert clean_branch("DSM Mikocheni") == "Dar es Salaam"
    assert clean_branch(" ARUSHA") == "Arusha"
    assert clean_branch("Nairobi") is None
    assert clean_payment("M-Pesa") == "mpesa"
    assert clean_payment("Tigo Pesa") == "tigopesa"
    assert clean_payment("CASH") == "cash"
    assert normalise_item("3-Seater Sofa") == "3 seater sofa"
    assert normalise_item("three seater sofa") == "3 seater sofa"
    assert normalise_item("DINING TABLE 6 SEATER") == "dining table 6 seater"
    print("All helper tests passed")