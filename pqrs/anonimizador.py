import re

_PATRONES = [
    ("[CORREO]", re.compile(r"[\w.\-+]+@[\w\-]+\.[\w.\-]+")),
    ("[DOCUMENTO]", re.compile(r"(?i)\b(?:c\.?\s?c\.?|cedula|cédula|nit)\s*(?:no\.?|#|:)?\s*[\d.,]{6,14}")),
    ("[TELEFONO]", re.compile(r"(?<!\d)(?:\+?57[\s-]?)?3\d{2}[\s-]?\d{3}[\s-]?\d{4}(?!\d)")),
    ("[DOCUMENTO]", re.compile(r"(?<!\d)\d{1,3}(?:\.\d{3}){2,3}(?!\d)")),
]

def anonimizar(texto: str) -> str:
    if not isinstance(texto, str):
        return ""
    for marcador, patron in _PATRONES:
        texto = patron.sub(marcador, texto)
    return re.sub(r"\s+", " ", texto).strip()