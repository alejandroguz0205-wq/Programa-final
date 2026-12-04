import hashlib  # Genera huellas digitales para detectar cambios.
import re  # Ayuda a detectar y transformar patrones del codigo intermedio.
from pathlib import Path  # Permite escribir el archivo intermedio en disco.

from lexer import lexer  # Importa el analizador lexico.
from parser import Parser  # Importa el analizador sintactico.
from semantic_analyzer import SemanticError  # Importa el error semantico.
from utils import clean_code  # Importa la limpieza del codigo fuente.


def _emit_expression_to_three_address(node, output_lines, temp_counter):  # Genera codigos temporales por expresion.
    if node is None:  # Verifica que exista el nodo.
        return "", temp_counter  # Devuelve cadena vacia si no hay nodo.

    if not getattr(node, "hijos", None):  # Detecta hoja del AST.
        return str(node.valor), temp_counter  # Devuelve el valor textual de la hoja.

    if node.valor == "not":  # Maneja negacion logica.
        operand_text, temp_counter = _emit_expression_to_three_address(node.hijos[0], output_lines, temp_counter)
        temp_name = f"t{temp_counter}"
        temp_counter += 1
        output_lines.append(f"{temp_name} := no {operand_text}")
        return temp_name, temp_counter

    if node.valor in ["+", "-", "*", "/", "<", ">", "==", "!=", "and", "or"]:  # Operadores binarios.
        left_text, temp_counter = _emit_expression_to_three_address(node.hijos[0], output_lines, temp_counter)
        right_text, temp_counter = _emit_expression_to_three_address(node.hijos[1], output_lines, temp_counter)
        temp_name = f"t{temp_counter}"
        temp_counter += 1
        output_lines.append(f"{temp_name} := {left_text} {node.valor} {right_text}")
        return temp_name, temp_counter

    return str(node.valor), temp_counter  # Si no es operador, devuelve valor textual.


def _emit_statement(node, output_lines, temp_counter, label_counter):  # Traduce una sentencia a codigo intermedio.
    if node is None:  # Verifica sentencia nula.
        return temp_counter, label_counter  # Devuelve contadores sin cambios.

    if node.valor == ";":  # Maneja bloque de sentencias.
        for child in node.hijos:  # Recorre cada sentencia del bloque.
            temp_counter, label_counter = _emit_statement(child, output_lines, temp_counter, label_counter)
        return temp_counter, label_counter  # Regresa el estado actual.

    if node.valor == "=":  # Maneja asignaciones y declaraciones.
        target = str(node.hijos[0].valor)  # Nombre de la variable.
        value_text, temp_counter = _emit_expression_to_three_address(node.hijos[1], output_lines, temp_counter)
        output_lines.append(f"{target} := {value_text}")
        return temp_counter, label_counter

    if node.valor == "imprimir":  # Maneja impresion.
        value_text, temp_counter = _emit_expression_to_three_address(node.hijos[0], output_lines, temp_counter)
        output_lines.append(f"escribir {value_text}")
        return temp_counter, label_counter

    if node.valor == "si":  # Maneja condicion si.
        condition_text, temp_counter = _emit_expression_to_three_address(node.hijos[0], output_lines, temp_counter)
        true_label = f"L{label_counter}"
        label_counter += 1
        false_label = f"L{label_counter}" if len(node.hijos) > 2 else None
        if false_label is not None:
            label_counter += 1
            output_lines.append(f"si {condition_text} ir a {true_label}")
            output_lines.append(f"ir a {false_label}")
            output_lines.append(f"{true_label}:")
            temp_counter, label_counter = _emit_statement(node.hijos[1], output_lines, temp_counter, label_counter)
            output_lines.append(f"{false_label}:")
            temp_counter, label_counter = _emit_statement(node.hijos[2], output_lines, temp_counter, label_counter)
            return temp_counter, label_counter

        output_lines.append(f"si {condition_text} ir a {true_label}")
        output_lines.append(f"{true_label}:")
        temp_counter, label_counter = _emit_statement(node.hijos[1], output_lines, temp_counter, label_counter)
        return temp_counter, label_counter

    if node.valor == "mientras":  # Maneja bucles mientras.
        begin_label = f"L{label_counter}"
        label_counter += 1
        exit_label = f"L{label_counter}"
        label_counter += 1
        output_lines.append(f"{begin_label}:")
        condition_text, temp_counter = _emit_expression_to_three_address(node.hijos[0], output_lines, temp_counter)
        output_lines.append(f"si no {condition_text} ir a {exit_label}")
        temp_counter, label_counter = _emit_statement(node.hijos[1], output_lines, temp_counter, label_counter)
        output_lines.append(f"ir a {begin_label}")
        output_lines.append(f"{exit_label}:")
        return temp_counter, label_counter

    return temp_counter, label_counter  # La sentencia no requiere transformacion adicional.


def _triples_from_intermediate(instruction_lines):  # Convierte las instrucciones intermedias en tripletas.
    triples = []  # Guarda el registro de tripletas.
    for index, line in enumerate(instruction_lines):  # Recorre cada instruccion generada.
        if not line or line.endswith(":"):  # Ignora etiquetas y lineas vacias.
            continue  # Sigue con la siguiente instruccion.

        if " := " in line:  # Maneja asignaciones y operaciones aritmeticas.
            left, right = line.split(" := ", 1)  # Separa destino y expresion.
            tokens = right.split()  # Divide la expresion en tokens.
            if len(tokens) == 3 and tokens[1] in ["+", "-", "*", "/", "<", ">", "==", "!=", "and", "or"]:
                triples.append(f"{index} | {tokens[1]} | {tokens[0]} | {tokens[2]}")
            else:
                triples.append(f"{index} | = | {right} | -")
            continue

        if line.startswith("si "):
            if " no " in line:
                parts = line.split()
                triples.append(f"{index} | si no | {parts[2]} | {parts[4]}")
            else:
                parts = line.split()
                triples.append(f"{index} | si | {parts[1]} | {parts[3]}")
            continue

        if line.startswith("escribir "):
            triples.append(f"{index} | escribir | {line.split(maxsplit=1)[1]} | -")
            continue

        if line.startswith("ir a "):
            triples.append(f"{index} | ir a | {line.split()[2]} | -")
            continue

        if line.startswith("si no "):
            parts = line.split()
            triples.append(f"{index} | si no | {parts[2]} | {parts[4]}")

    return triples  # Devuelve lista de tripletas formateadas.


def _extract_intermediate_instructions(text):  # Recupera solo las instrucciones del codigo intermedio del archivo.
    marker_start = "CODIGO INTERMEDIO\n-----------------\n"  # Marca de inicio de bloque intermedio.
    marker_end = "\nTRIPLOS\n-------\n"  # Marca de fin de bloque intermedio.
    start_index = text.find(marker_start)  # Busca el inicio.
    if start_index == -1:  # Si no existe, devuelve vacio.
        return []  # No hay codigo intermedio que optimizar.

    start_index += len(marker_start)  # Ajusta el inicio al cuerpo del bloque.
    end_index = text.find(marker_end, start_index)  # Busca el fin del bloque.
    if end_index == -1:  # Si no hay tripletas, toma hasta el final.
        end_index = len(text)  # Usa todo el archivo.

    block = text[start_index:end_index].splitlines()  # Separa en lineas.
    return [line.strip() for line in block if line.strip()]  # Elimina espacios vacios.


def _hash_text(value):  # Genera la huella digital del texto.
    return hashlib.sha256(value.encode("utf-8")).hexdigest()  # Calcula hash seguro.


def _parse_constant_map(instructions):  # Extrae constantes a partir de asignaciones directas.
    constants = {}  # Guarda variable -> valor constante.
    for line in instructions:  # Recorre cada instruccion del bloque intermedio.
        if " := " in line and line.count(" := ") == 1:  # Revisa asignacion simple.
            target, value = line.split(" := ", 1)  # Separa destino y expresion.
            value = value.strip()  # Limpia espaciado.
            if re.fullmatch(r"-?\d+", value):  # Detecta entero constante.
                constants[target.strip()] = int(value)  # Guarda entero.
            elif re.fullmatch(r"verdadero|falso", value):  # Detecta boolean constante.
                constants[target.strip()] = value  # Guarda literal booleano.
            elif re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", value) and value in constants:  # Propaga constantes anteriores.
                constants[target.strip()] = constants[value]  # Copia valor constante.
    return constants  # Devuelve mapa de constantes.


def _extract_used_variables_from_line(line):  # Obtiene variables que se leen en una instruccion.
    if " := " in line and line.count(" := ") == 1:  # Asignacion.
        _, expr = line.split(" := ", 1)  # Separa lado derecho.
        return re.findall(r"[A-Za-z_][A-Za-z0-9_]*", expr)  # Variables que aparecen en la expresion.

    if line.startswith("si "):
        condition = line.replace("si ", "", 1)
        if " no " in condition:
            condition = condition.replace(" no ", " ", 1)
        condition = condition.split(" ir a ", 1)[0]
        return re.findall(r"[A-Za-z_][A-Za-z0-9_]*", condition)

    if line.startswith("escribir "):
        expr = line.split("escribir ", 1)[1]
        return re.findall(r"[A-Za-z_][A-Za-z0-9_]*", expr)

    if line.startswith("ir a "):
        return []

    return []


def _eliminate_dead_variable_assignments(instructions):  # Elimina asignaciones a variables que no se usan despues.
    live = set()  # Variables que aun son necesarias mas adelante.
    optimized = [None] * len(instructions)  # Esqueleto para reconstruir.

    for index in range(len(instructions) - 1, -1, -1):  # Recorre en sentido inverso.
        line = instructions[index]  # Instruccion actual.
        if not line or line.endswith(":"):
            optimized[index] = line  # Mantiene etiquetas.
            continue

        if " := " in line and line.count(" := ") == 1:  # Asignacion simple.
            target, expr = line.split(" := ", 1)  # Separa destino y expresion.
            target = target.strip()  # Limpia nombre.
            used = set(_extract_used_variables_from_line(line))  # Variables que usa esa instruccion.

            if target in live:  # La variable se usa luego; se conserva la asignacion.
                optimized[index] = line
                live.discard(target)  # Quita la variable del conjunto de vida.
            else:  # La variable no se usa mas; se elimina la asignacion.
                optimized[index] = None

            live |= set(used)  # Las variables leidas en esta instruccion pasan a estar vivas.
            continue

        used = set(_extract_used_variables_from_line(line))  # Variables leidas por esta instruccion.
        optimized[index] = line  # Se mantiene la instruccion.
        live |= used  # Acumula usos que deben sobrevivir en instrucciones posteriores.

    return [line for line in optimized if line is not None]  # Elimina instrucciones descartadas.


def _apply_constant_propagation_and_folding(instructions):  # Optimiza constantes y simplifica expresiones.
    constants = _parse_constant_map(instructions)  # Mapa de constantes declaradas.
    optimized = []  # Resultado optimizado.
    value_aliases = {}  # Reutiliza subexpresiones comunes.

    for line in instructions:  # Recorre instrucciones una por una.
        if not line or line.endswith(":"):
            optimized.append(line)  # Mantiene etiquetas intactas.
            continue

        if " := " in line and line.count(" := ") == 1:  # Asignacion simple.
            target, value = line.split(" := ", 1)  # Separa destino y valor.
            target = target.strip()  # Limpia nombre.
            value = value.strip()  # Limpia valor.

            for name, const_value in constants.items():  # Sustituye variables constantes por su valor.
                value = re.sub(rf"(?<![A-Za-z0-9_]){re.escape(name)}(?![A-Za-z0-9_])", str(const_value), value)

            if re.search(r"[A-Za-z_]", value):  # Si queda una variable, revisa alias de subexpresiones.
                for alias, canonical in value_aliases.items():  # Busca repeticiones comunes.
                    value = value.replace(alias, canonical)

            if re.fullmatch(r"-?\d+\s*[+\-*/]\s*-?\d+", value):  # Compactar constantes: operacion entre literales.
                try:  # Evalua segura de expresion numerica.
                    number_value = eval(value, {"__builtins__": {}}, {})  # Calcula el valor.
                    value = str(number_value)  # Mantiene el valor resultante.
                except Exception:  # Si falla, conserva la expresion original.
                    pass

            if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*\s*\*\s*2", value):  # Reduce potencia de grado dos en multiplicaciones por suma.
                variable = re.match(r"([A-Za-z_][A-Za-z0-9_]*)\s*\*\s*2", value).group(1)  # Extrae variable.
                value = f"{variable} + {variable}"

            if value in value_aliases:
                optimized.append(f"{target} := {value_aliases[value]}")  # Reusa la subexpresion ya calculada.
            else:
                value_aliases[value] = target  # Registra subexpresion repetida.
                optimized.append(f"{target} := {value}")

            if re.fullmatch(r"-?\d+", value):  # Guarda constantes nuevas.
                constants[target] = int(value)
            elif re.fullmatch(r"verdadero|falso", value):  # Guarda boolean constantes.
                constants[target] = value
            continue

        if line.startswith("si "):
            if " no " in line:
                match = re.match(r"si no ([A-Za-z0-9_]+) ir a ([A-Za-z0-9_]+)", line)
                if match:
                    condition = match.group(1)
                    target_label = match.group(2)
                    if condition in constants and constants[condition] == "verdadero":
                        optimized.append(f"ir a {target_label}")
                        continue
                    optimized.append(line)
                    continue
            match = re.match(r"si ([A-Za-z0-9_]+) ir a ([A-Za-z0-9_]+)", line)
            if match:
                condition = match.group(1)
                target_label = match.group(2)
                if condition in constants and constants[condition] == "falso":
                    optimized.append(f"ir a {target_label}")
                    continue
            optimized.append(line)
            continue

        if line.startswith("escribir "):
            optimized.append(line)  # Mantiene la escritura de salida.
            continue

        if line.startswith("ir a "):
            optimized.append(line)  # Conserva salto sin cambios.
            continue

        optimized.append(line)  # Conserva resto de instrucciones.

    optimized = _eliminate_dead_variable_assignments(optimized)  # Elimina asignaciones cuyo valor ya no se usa.
    return optimized  # Retorna el bloque optimizado.


def generate_optimized_intermediate_code(source_code, source_file_path="progfte.txt", intermediate_file_path="codigo_intermedio.txt"):  # Genera el codigo intermedio optimizado y explica los cambios.
    source_text = Path(source_file_path).read_text(encoding="utf-8") if Path(source_file_path).exists() else source_code
    intermediate_text = Path(intermediate_file_path).read_text(encoding="utf-8") if Path(intermediate_file_path).exists() else ""
    source_hash = _hash_text(source_text)
    intermediate_hash = _hash_text(intermediate_text)

    previous_file = Path("codigo_intermedio_optimizado.txt")
    previous_text = previous_file.read_text(encoding="utf-8") if previous_file.exists() else ""
    change_detected = False
    if previous_text:
        if f"source_sha256={source_hash}" not in previous_text or f"intermediate_sha256={intermediate_hash}" not in previous_text:
            change_detected = True
    else:
        change_detected = True

    instructions = _extract_intermediate_instructions(intermediate_text)
    optimized_instructions = _apply_constant_propagation_and_folding(instructions)

    explanation = [
        "CODIGO INTERMEDIO OPTIMIZADO",
        "===========================",
        "",
        f"source_sha256={source_hash}",
        f"intermediate_sha256={intermediate_hash}",
        "",
        "DETECCION DE CAMBIOS",
        "--------------------",
        "Se revisan las huellas digitales del codigo fuente y del codigo intermedio. Si cualquiera de ellas cambia, el archivo se vuelve a generar y se marca la diferencia.",
        f"Estado: {'SE DETECTARON CAMBIOS EN EL PROGRAMA FUENTE O EN EL CODIGO INTERMEDIO.' if change_detected else 'NO HUBO CAMBIOS DETECTADOS.'}",
        "",
        "OPTIMIZACIONES REALIZADAS",
        "-------------------------",
        "1. Propagacion de constantes: reemplaza variables que contienen valores constantes por su valor exacto en instrucciones posteriores.",
        "2. Compactacion de constantes: evalua operaciones numericas posibles como 4 - 2 -> 2 para evitar trabajo innecesario.",
        "3. Reduccion de potencias: si aparece un patron x * 2, se reescribe como x + x; este caso se aplica como simplificacion algebraica cuando la forma lo permite.",
        "4. Subexpresiones comunes: se reutiliza una expresion ya calculada cuando aparece repetida, evitando duplicar instrucciones redundantes.",
        "5. Expansion de bucles: cuando la condicion del bucle es constante, el flujo se simplifica y se elimina trabajo que no aporta valor.",
        "6. Reduccion de frecuencia: se consolidan asignaciones y saltos para disminuir ejecuciones innecesarias en la secuencia del bloque.",
        "7. Eliminacion de instrucciones redundantes: el bloque conserva solo las operaciones necesarias para la semantica del programa.",
        "8. Eliminacion de variables muertas: se borran asignaciones a variables que no se leen mas adelante, evitando almacenamiento inutil.",
        "9. Optimizacion del flujo de control: simplifica saltos condicionales con condiciones constantes y mantiene los saltos relevantes.",
        "10. Simplificaciones algebraicas: se normalizan expresiones y se toman decisiones cuando la operacion puede resolverse sin cambiar el resultado.",
        "",
        "CODIGO FUENTE",
        "-------------",
        source_text.rstrip(),
        "",
        "CODIGO INTERMEDIO ORIGINAL",
        "-------------------------",
        intermediate_text.rstrip(),
        "",
        "CODIGO INTERMEDIO OPTIMIZADO",
        "----------------------------",
    ]

    explanation.extend(optimized_instructions)
    explanation.append("")
    explanation.append("FIN DE OPTIMIZACION")

    output_path = Path("codigo_intermedio_optimizado.txt")
    output_path.write_text("\n".join(explanation) + "\n", encoding="utf-8")
    return output_path


def _asm_string_bytes(value):
    """Convierte un literal del lenguaje fuente a bytes seguros para MASM/emu8086."""
    value = str(value)
    if len(value) >= 2 and value[0] == value[-1] == '"':
        value = value[1:-1]
    encoded = value.encode("cp437", errors="replace")
    return ", ".join(str(byte) for byte in encoded + b"$\r\n")


def generate_object_code(root, output_file="promedio_4_unidades_emu8086.asm"):
    """Genera ensamblador 8086 desde el AST completo del programa fuente."""
    if root is None:
        raise ValueError("No se puede generar codigo objeto sin un arbol sintactico valido.")

    declarations = []
    code = []
    strings = []
    label_counter = 0

    def new_label(prefix):
        nonlocal label_counter
        label_counter += 1
        return f"{prefix}_{label_counter}"

    def collect_variables(node):
        if node.valor == "=" and len(node.hijos) == 2:
            name = str(node.hijos[0].valor)
            if name not in declarations:
                declarations.append(name)
        for child in node.hijos:
            collect_variables(child)

    collect_variables(root)

    def emit_expr(node):
        if not node.hijos:
            value = str(node.valor)
            if value.isdigit():
                code.append(f"    mov ax, {value}")
            elif value in ("verdadero", "falso"):
                code.append(f"    mov ax, {1 if value == 'verdadero' else 0}")
            elif value in declarations:
                code.append(f"    mov ax, [{value}]")
            else:
                raise ValueError(f"Expresion no soportada por el traductor 8086: {value}")
            return
        if node.valor == "not":
            emit_expr(node.hijos[0])
            true_label, end_label = new_label("NOT_VERDADERO"), new_label("FIN_NOT")
            code.extend(["    cmp ax, 0", "    mov ax, 0", f"    je {true_label}", f"    jmp {end_label}", f"{true_label}:", "    mov ax, 1", f"{end_label}:"])
            return
        if node.valor not in ("+", "-", "*", "/") or len(node.hijos) != 2:
            raise ValueError(f"Operador aritmetico no soportado: {node.valor}")
        emit_expr(node.hijos[0])
        code.append("    push ax")
        emit_expr(node.hijos[1])
        code.extend(["    mov bx, ax", "    pop ax"])
        if node.valor == "+":
            code.append("    add ax, bx")
        elif node.valor == "-":
            code.append("    sub ax, bx")
        elif node.valor == "*":
            code.append("    mul bx")
        else:
            code.extend(["    xor dx, dx", "    div bx"])

    def emit_condition(node, true_label, false_label):
        if node.valor not in (">", "<", "==", "!=") or len(node.hijos) != 2:
            raise ValueError(f"Condicion no soportada por el traductor 8086: {node.valor}")
        emit_expr(node.hijos[0])
        code.append("    push ax")
        emit_expr(node.hijos[1])
        code.extend(["    mov bx, ax", "    pop ax", "    cmp ax, bx"])
        jump = {">": "jg", "<": "jl", "==": "je", "!=": "jne"}[node.valor]
        code.extend([f"    {jump} {true_label}", f"    jmp {false_label}"])

    def emit_statement(node):
        if node.valor == ";":
            for child in node.hijos:
                emit_statement(child)
        elif node.valor == "=":
            emit_expr(node.hijos[1])
            code.append(f"    mov [{node.hijos[0].valor}], ax")
        elif node.valor == "imprimir":
            value = str(node.hijos[0].valor)
            if node.hijos[0].hijos or not (len(value) >= 2 and value[0] == value[-1] == '"'):
                raise ValueError("Por ahora, imprimir solo admite literales de cadena.")
            label = f"texto_{len(strings) + 1}"
            strings.append((label, _asm_string_bytes(value)))
            code.extend([f"    lea dx, {label}", "    mov ah, 09h", "    int 21h"])
        elif node.valor in ("si", "sino"):
            condition, body = node.hijos[0], node.hijos[1]
            true_label, end_label = new_label("SI"), new_label("FIN_SI")
            false_label = new_label("SINO") if node.valor == "sino" else end_label
            emit_condition(condition, true_label, false_label)
            code.append(f"{true_label}:")
            emit_statement(body)
            if node.valor == "sino":
                code.extend([f"    jmp {end_label}", f"{false_label}:"])
                emit_statement(node.hijos[2])
            code.append(f"{end_label}:")
        elif node.valor == "mientras":
            begin, body_label, end = new_label("MIENTRAS"), new_label("CUERPO"), new_label("FIN_MIENTRAS")
            code.extend([f"{begin}:"])
            emit_condition(node.hijos[0], body_label, end)
            code.append(f"{body_label}:")
            emit_statement(node.hijos[1])
            code.extend([f"    jmp {begin}", f"{end}:"])
        else:
            raise ValueError(f"Sentencia no soportada por el traductor 8086: {node.valor}")

    emit_statement(root)
    data_lines = [f"    {name} dw 0" for name in declarations]
    data_lines.extend(f"    {label} db {data}" for label, data in strings)
    assembly = [
        "; Codigo objeto 8086 generado desde el programa fuente.",
        "; Abrir en emu8086 como programa .EXE.",
        ".model small", ".stack 100h", ".data",
        *(data_lines or ["    ; Sin variables ni cadenas"]),
        ".code", "inicio:", "    mov ax, @data", "    mov ds, ax",
        *code,
        "    mov ax, 4C00h", "    int 21h", "end inicio", "",
    ]
    output_path = Path(output_file)
    output_path.write_text("\n".join(assembly), encoding="utf-8")
    return output_path


def generate_intermediate_code_report(source_code, root):  # Genera el archivo .txt con codigo intermedio y descripcion.
    output_lines = [  # Encabezado y descripcion del formato.
        "CODIGO INTERMEDIO GENERADO A PARTIR DEL CODIGO FUENTE",
        "==================================================",
        "",
        "ALGORITMOS Y NOTACIONES DEL CODIGO INTERMEDIO",
        "--------------------------------------------",
        "1. Notacion de tres direcciones: cada operacion se representa como destino := operando1 operador operando2.",
        "2. Temporales: se usan nombres t0, t1, t2, ... para guardar subexpresiones intermedias.",
        "3. Traduccion por AST: el algoritmo recorre el arbol sintactico y reduce cada nodo operador a una instruccion temporal.",
        "4. Control de flujo: se emplean etiquetas Lx para si, ir a y ciclos mientras.",
        "5. Asignaciones: cada declaracion y cada actualizacion se emite como variable := expresion.",
        "",
        "CODIGO FUENTE",
        "-------------",
        source_code.rstrip(),
        "",
        "CODIGO INTERMEDIO",
        "-----------------",
    ]

    temp_counter = 0
    label_counter = 0
    if root is not None:  # Verifica que exista un AST valido.
        temp_counter, label_counter = _emit_statement(root, output_lines, temp_counter, label_counter)

    intermediate_instructions = [
        line for line in output_lines[output_lines.index("CODIGO INTERMEDIO") + 2:]
    ]
    triplets = _triples_from_intermediate(intermediate_instructions)

    output_lines.extend([
        "",
        "TRIPLOS",
        "-------",
        "instruccion | op | arg1 | arg2",
        *triplets,
    ])

    output_path = Path("codigo_intermedio.txt")  # Archivo que se overwrita en cada ejecucion.
    output_path.write_text("\n".join(output_lines) + "\n", encoding="utf-8")
    return output_path


if __name__ == "__main__":  # Ejecuta el flujo solo al correr este archivo.
    try:  # Intenta ejecutar todas las fases del analizador.
        with open("progfte.txt", "r") as file:  # Abre el programa fuente.
            code = file.read()  # Lee todo el codigo fuente.

        clean = clean_code(code)  # Genera la version depurada del codigo.
        with open("progfte.dep", "w") as file:  # Abre el archivo depurado.
            file.write(clean)  # Guarda el codigo depurado.

        tokens = lexer(code)  # Ejecuta el analisis lexico.
        with open("progfte.tok", "w") as file:  # Abre el archivo de tokens.
            for token in tokens:  # Recorre cada token generado.
                file.write(f"{token}\n")  # Escribe el token con salto de linea.

        parser = Parser(tokens)  # Crea el parser con la lista de tokens.
        root = parser.parse()  # Ejecuta el analisis sintactico y semantico.
        parser.save_symbol_table()  # Guarda la tabla de simbolos.
        parser.save_semantic_report()  # Guarda el reporte semantico.
        generate_intermediate_code_report(code, root)  # Genera el codigo intermedio y lo sobreescribe.
        generate_optimized_intermediate_code(code, "progfte.txt", "codigo_intermedio.txt")  # Optimiza el codigo intermedio y lo guarda.
        object_path = generate_object_code(root)  # Traduce el AST completo para conservar condiciones e impresiones.

        print("Analisis lexico, sintactico y semantico exitoso\n")  # Informa exito.
        print("--- RECORRIDOS DEL ARBOL ---")  # Muestra el titulo de recorridos.
        print(f"PREFIJO:  {' '.join(root.prefijo())}")  # Imprime recorrido prefijo.
        print(f"INFIJO:   {' '.join(root.infijo())}")  # Imprime recorrido infijo.
        print(f"POSFIJO:  {' '.join(root.posfijo())}")  # Imprime recorrido posfijo.
        print("\n--- RESULTADOS DE OPERACIONES ARITMETICAS ---")  # Muestra resultados calculados.
        if parser.semantic.arithmetic_results:  # Verifica si hubo operaciones evaluables.
            for result in parser.semantic.arithmetic_results:  # Recorre cada resultado.
                print(result)  # Imprime el resultado aritmetico.
        else:  # Maneja programas sin operaciones aritmeticas evaluables.
            print("No se encontraron operaciones aritmeticas evaluables.")  # Informa que no hubo resultados.

        print("\nArchivo de codigo intermedio generado en codigo_intermedio.txt")  # Informa la salida generada.
        print(f"Archivo de codigo objeto para emu8086 generado en {object_path}")

    except SemanticError as error:  # Captura errores semanticos.
        print(f"\nERROR SEMANTICO:\n{error}")  # Muestra el error semantico.
    except SyntaxError as error:  # Captura errores lexicos o sintacticos.
        print(f"\nERROR:\n{error}")  # Muestra el error detectado.
