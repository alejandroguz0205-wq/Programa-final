import re  # Permite usar expresiones regulares.


tokens = [  # Define los patrones que reconoce el lexer.
    ("COMMENT", r"//.*"),  # Reconoce comentarios de una linea.
    ("SKIP", r"[ \t]+"),  # Reconoce espacios y tabuladores.
    ("NEWLINE", r"\n"),  # Reconoce saltos de linea.
    ("NUMBER", r"\d+"),  # Reconoce numeros enteros.
    ("STRING", r"\".*?\""),  # Reconoce cadenas entre comillas.
    ("IGUAL", r"=="),  # Reconoce el operador de igualdad.
    ("DIFERENTE", r"!="),  # Reconoce el operador diferente.
    ("ASSIGN", r"="),  # Reconoce el operador de asignacion.
    ("PLUS", r"\+"),  # Reconoce el operador suma.
    ("MINUS", r"-"),  # Reconoce el operador resta.
    ("MULT", r"\*"),  # Reconoce el operador multiplicacion.
    ("DIV", r"/"),  # Reconoce el operador division.
    ("LPAREN", r"\("),  # Reconoce parentesis de apertura.
    ("RPAREN", r"\)"),  # Reconoce parentesis de cierre.
    ("SEMICOLON", r";"),  # Reconoce punto y coma.
    ("MENORQ", r"<"),  # Reconoce menor que.
    ("MAYORQ", r">"),  # Reconoce mayor que.
    ("ID", r"[a-zA-Z][a-zA-Z0-9]*"),  # Reconoce identificadores.
]  # Cierra la lista de patrones.

keywords = {  # Define las palabras reservadas del lenguaje.
    "entero",  # Declara tipo entero.
    "cadena",  # Declara tipo cadena.
    "booleano",  # Declara tipo booleano.
    "verdadero",  # Representa literal booleano verdadero.
    "falso",  # Representa literal booleano falso.
    "si",  # Inicia una condicion.
    "sino",  # Inicia el bloque alternativo.
    "mientras",  # Inicia un bucle en espanol.
    "while",  # Inicia un bucle estilo while.
    "imprimir",  # Imprime expresiones enteras, booleanas o cadenas.
    "leer",  # Reconoce la lectura opcional.
    "and",  # Representa operador logico AND.
    "or",  # Representa operador logico OR.
    "not",  # Representa operador logico NOT.
    "pf2025",  # Marca el inicio del programa.
    "decl",  # Marca la seccion de declaraciones.
    "inicio",  # Marca el inicio del cuerpo.
    "fin",  # Marca el fin del programa.
}  # Cierra el conjunto de palabras reservadas.


def lexer(code):  # Convierte el codigo fuente en tokens.
    result = []  # Guarda los tokens encontrados.
    line = 1  # Lleva la linea actual.
    col = 1  # Lleva la columna actual.
    original_code = code  # Conserva el codigo para reportar errores.

    while code:  # Repite mientras quede texto por analizar.
        match = None  # Reinicia la coincidencia actual.
        for token_type, pattern in tokens:  # Prueba cada patron disponible.
            regex = re.compile(pattern)  # Compila el patron regular.
            match = regex.match(code)  # Intenta reconocer desde el inicio.
            if match:  # Entra si encontro un token.
                text = match.group(0)  # Extrae el texto reconocido.
                if token_type == "NEWLINE":  # Verifica si es salto de linea.
                    line += 1  # Avanza a la siguiente linea.
                    col = 1  # Reinicia la columna.
                elif token_type == "COMMENT":  # Verifica si es comentario.
                    col += len(text)  # Avanza la columna sin guardar token.
                elif token_type == "SKIP":  # Verifica si es espacio.
                    col += len(text)  # Avanza la columna sin guardar token.
                else:  # Procesa tokens utiles.
                    real_type = token_type  # Usa el tipo reconocido inicialmente.
                    if token_type == "ID" and text in keywords:  # Detecta palabras reservadas.
                        real_type = "KEYWORD"  # Cambia ID por KEYWORD.

                    result.append((real_type, text, line, col))  # Guarda token y posicion.
                    col += len(text)  # Avanza la columna segun el texto.

                code = code[len(text):]  # Elimina del codigo el texto reconocido.
                break  # Sale del ciclo de patrones.

        if not match:  # Detecta caracteres no reconocidos.
            error_line = original_code.split("\n")[line - 1]  # Obtiene la linea del error.
            raise SyntaxError(  # Lanza un error lexico claro.
                f"Error lexico en linea {line}, col {col}\n{error_line}\n{' ' * (col - 1)}^"
            )  # Cierra el mensaje del error.

    return result  # Regresa la lista final de tokens.
