from pathlib import Path

from lexer import lexer
from main import generate_intermediate_code_report
from parser import Parser


def test_generate_intermediate_code_report_overwrites_file():
    code = Path("progfte.txt").read_text(encoding="utf-8")
    tokens = lexer(code)
    parser = Parser(tokens)
    root = parser.parse()

    output_path = generate_intermediate_code_report(code, root)

    assert output_path == Path("codigo_intermedio.txt")
    text = output_path.read_text(encoding="utf-8")
    assert "ALGORITMOS Y NOTACIONES DEL CODIGO INTERMEDIO" in text
    assert "NOTACION DE TRES DIRECCIONES" in text
    assert "t" in text.lower()
