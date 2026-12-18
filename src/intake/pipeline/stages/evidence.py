import re

from intake.domain.schemas import DocumentPage, SpecCandidate
from intake.pipeline.stages.normalize import parse_measurement

# (code, name, [patterns]) — deterministic regex over extracted page text.
_PATTERNS: list[tuple[str, str, list[re.Pattern[str]]]] = [
    ("weight", "Weight", [
        re.compile(r"Weight[:\s]+([0-9]+(?:[.,][0-9]+)?\s*(?:kg|g|lb))", re.IGNORECASE),
    ]),
    ("dimensions", "Dimensions", [
        re.compile(r"Dimensions[:\s]+([0-9]+(?:[.,][0-9]+)?\s*[x×]\s*[0-9]+(?:[.,][0-9]+)?"
                   r"\s*[x×]\s*[0-9]+(?:[.,][0-9]+)?\s*(?:mm|cm|in))", re.IGNORECASE),
    ]),
    ("noise_level", "Noise level", [
        re.compile(r"Noise\s*level[:\s]+([0-9]+(?:[.,][0-9]+)?\s*dBA)", re.IGNORECASE),
    ]),
    ("pressure_range", "Pressure range", [
        re.compile(r"Pressure\s*range[:\s]+([0-9]+(?:[.,][0-9]+)?\s*[-–]\s*[0-9]+(?:[.,][0-9]+)?"
                   r"\s*cm\s*H[₂2]O)", re.IGNORECASE),
    ]),
    ("power_supply", "Power supply", [
        re.compile(r"Power\s*supply\s*:\s*([^\n]{3,60})", re.IGNORECASE),
    ]),
]


def extract_specs(pages: list[DocumentPage]) -> list[SpecCandidate]:
    out: list[SpecCandidate] = []
    seen: set[tuple[str, int]] = set()
    for page in pages:
        text = page.text or ""
        for code, name, patterns in _PATTERNS:
            for rx in patterns:
                m = rx.search(text)
                if not m:
                    continue
                if (code, page.page_number) in seen:
                    break
                value = m.group(1).strip()
                num, unit = parse_measurement(value)
                out.append(SpecCandidate(
                    parameter_code=code,
                    parameter_name_original=name,
                    value_text_original=value,
                    value_numeric=num,
                    value_unit_code=unit,
                    quote_original=m.group(0).strip(),
                    page_number=page.page_number,
                ))
                seen.add((code, page.page_number))
                break
    return out