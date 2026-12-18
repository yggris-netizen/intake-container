import re

_NUM_UNIT = re.compile(
    r"^\s*([0-9]+(?:[.,][0-9]+)?)"
    r"(?:\s*[-–]\s*[0-9]+(?:[.,][0-9]+)?)?"
    r"\s*([A-Za-zА-Яа-я/%°][A-Za-zА-Яа-я0-9/°]*)?"
)
_UNIT_ALIASES = {
    "kg": "kg", "g": "g", "lb": "lb",
    "mm": "mm", "cm": "cm", "in": "in",
    "dba": "dBA", "db": "dB",
    "cmh2o": "cmH2O", "cm h2o": "cmH2O", "cmh₂o": "cmH2O",
    "v": "V", "w": "W", "hz": "Hz",
}


def parse_measurement(value_text: str) -> tuple[float | None, str | None]:
    m = _NUM_UNIT.match(value_text or "")
    if not m:
        return None, None
    num = float(m.group(1).replace(",", "."))
    unit = m.group(2)
    if unit:
        unit = _UNIT_ALIASES.get(unit.lower(), unit)
    return num, unit