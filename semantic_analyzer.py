from dataclasses import dataclass  # Importa decorador para clases de datos.


class SemanticError(Exception):  # Define errores propios del analisis semantico.
    pass  # Mantiene la clase sin agregar comportamiento extra.


@dataclass  # Genera constructor y representacion automaticamente.
class SymbolInfo:  # Representa una entrada de la tabla de simbolos.
    tipo: str  # Guarda el tipo declarado.
    valor: str  # Guarda el valor o expresion asignada.
    linea: int  # Guarda la linea de declaracion.
    columna: int  # Guarda la columna de declaracion.
    valor_calculado: object = None  # Guarda el resultado evaluado cuando se conoce.


@dataclass  # Genera constructor y representacion automaticamente.
class ExpressionInfo:  # Representa el resultado semantico de una expresion.
    tipo: str  # Guarda el tipo inferido.
    valor: str  # Guarda la representacion textual.
    valor_calculado: object = None  # Guarda el valor evaluado cuando se conoce.


class SemanticAnalyzer:  # Ejecuta las validaciones semanticas.
    def __init__(self):  # Inicializa estructuras semanticas.
        self.symbol_table = {}  # Guarda variables declaradas.
        self.semantic_stack = []  # Guarda tipos durante la evaluacion.
        self.stack_trace = []  # Guarda historial de la pila.
        self.actions = []  # Guarda acciones semanticas validas.
        self.arithmetic_results = []  # Guarda resultados de operaciones aritmeticas.

    def error(self, token, message):  # Construye y lanza un error semantico.
        raise SemanticError(  # Lanza excepcion semantica.
            f"Error Semantico en linea {token[2]}, col {token[3]}: {message}"  # Incluye posicion y causa.
        )  # Cierra la excepcion.

    def _trace_stack(self, action):  # Registra el estado actual de la pila.
        snapshot = ", ".join(self.semantic_stack) if self.semantic_stack else "vacia"  # Prepara vista de pila.
        self.stack_trace.append(f"{action} | pila: [{snapshot}]")  # Guarda accion y estado.

    def _push_type(self, tipo, label):  # Agrega un tipo a la pila.
        self.semantic_stack.append(tipo)  # Inserta el tipo al final.
        self._trace_stack(f"PUSH {label} -> {tipo}")  # Registra el movimiento PUSH.

    def _pop_type(self, token, expected_context):  # Extrae un tipo de la pila.
        if not self.semantic_stack:  # Verifica que la pila tenga datos.
            self.error(token, f"La pila semantica esta vacia al evaluar {expected_context}.")  # Reporta pila vacia.
        tipo = self.semantic_stack.pop()  # Extrae el ultimo tipo.
        self._trace_stack(f"POP {expected_context} -> {tipo}")  # Registra el movimiento POP.
        return tipo  # Devuelve el tipo extraido.

    def _format_value(self, value):  # Formatea un valor calculado para salida.
        if value is None:  # Detecta valor desconocido.
            return "desconocido"  # Devuelve etiqueta clara.
        if isinstance(value, float) and value.is_integer():  # Evita imprimir 5.0.
            return str(int(value))  # Convierte enteros exactos a texto entero.
        return str(value)  # Devuelve cualquier otro valor como texto.

    def _calculate_arithmetic(self, operator, left_value, right_value):  # Calcula una operacion aritmetica.
        if left_value is None or right_value is None:  # Si falta algun valor no se puede evaluar.
            return None  # Indica resultado desconocido.
        if operator == "+":  # Suma.
            return left_value + right_value  # Devuelve suma.
        if operator == "-":  # Resta.
            return left_value - right_value  # Devuelve resta.
        if operator == "*":  # Multiplicacion.
            return left_value * right_value  # Devuelve producto.
        if operator == "/":  # Division.
            return left_value / right_value  # Devuelve cociente.
        return None  # Operador no calculable.

    def finish_expression(self, token, context):  # Cierra la evaluacion de una expresion.
        if self.semantic_stack:  # Revisa si quedo un tipo pendiente.
            self._pop_type(token, context)  # Consume el tipo final de la expresion.

    def declare_variable(self, tipo_token, name_token):  # Declara una variable nueva.
        tipo = tipo_token[1]  # Extrae el tipo declarado.
        name = name_token[1]  # Extrae el nombre de variable.

        if name in self.symbol_table:  # Detecta declaracion duplicada.
            previous = self.symbol_table[name]  # Obtiene declaracion anterior.
            self.error(  # Reporta variable repetida.
                name_token,  # Usa la posicion actual.
                (  # Construye mensaje multilinea.
                    f"La variable '{name}' ya fue declarada en linea "  # Indica la variable duplicada.
                    f"{previous.linea}, col {previous.columna}."  # Indica ubicacion previa.
                ),  # Cierra el mensaje.
            )  # Cierra el reporte de error.

        self.symbol_table[name] = SymbolInfo(  # Crea entrada en la tabla.
            tipo=tipo,  # Guarda el tipo declarado.
            valor="None",  # Inicializa sin valor.
            linea=name_token[2],  # Guarda linea de declaracion.
            columna=name_token[3],  # Guarda columna de declaracion.
        )  # Cierra la entrada de simbolo.
        self.actions.append(  # Registra accion semantica.
            f"Declaracion valida: {name} : {tipo} "  # Describe la declaracion.
            f"(linea {name_token[2]}, col {name_token[3]})"  # Agrega ubicacion.
        )  # Cierra el registro de accion.

    def require_variable(self, token):  # Exige que una variable exista.
        name = token[1]  # Extrae el nombre usado.
        if name not in self.symbol_table:  # Detecta variable no declarada.
            self.error(token, f"La variable '{name}' no ha sido declarada.")  # Reporta el error.
        return self.symbol_table[name]  # Devuelve la informacion del simbolo.

    def literal(self, token):  # Obtiene tipo de literal o identificador.
        token_type, value = token[0], token[1]  # Separa tipo y lexema.

        if token_type == "NUMBER":  # Detecta numero entero.
            info = ExpressionInfo("entero", value, int(value))  # Crea informacion de entero.
        elif token_type == "STRING":  # Detecta cadena.
            info = ExpressionInfo("cadena", value)  # Crea informacion de cadena.
        elif token_type == "KEYWORD" and value in ["verdadero", "falso"]:  # Detecta booleano literal.
            info = ExpressionInfo("booleano", value, value == "verdadero")  # Crea informacion booleana.
        elif token_type == "ID":  # Detecta identificador.
            symbol = self.require_variable(token)  # Busca variable declarada.
            info = ExpressionInfo(symbol.tipo, value, symbol.valor_calculado)  # Usa el tipo declarado.
        else:  # Maneja tokens sin tipo valido.
            self.error(token, f"No se puede inferir el tipo de '{value}'.")  # Reporta inferencia fallida.

        self._push_type(info.tipo, info.valor)  # Mete el tipo en la pila.
        return info  # Devuelve la informacion inferida.

    def apply_unary_operator(self, op_token, operand_info):  # Valida operador unario.
        operator = op_token[1]  # Extrae el operador.

        if operator == "not":  # Verifica operador logico not.
            operand_type = self._pop_type(op_token, operand_info.valor)  # Saca tipo del operando.
            if operand_info.tipo != "booleano" or operand_type != "booleano":  # Valida que sea booleano.
                self.error(op_token, "El operador 'not' solo acepta expresiones booleanas.")  # Reporta tipo incorrecto.
            calculated = None if operand_info.valor_calculado is None else not operand_info.valor_calculado  # Calcula si se conoce.
            result = ExpressionInfo("booleano", f"not {operand_info.valor}", calculated)  # Crea resultado booleano.
            self._push_type(result.tipo, result.valor)  # Mete el resultado en la pila.
            self.actions.append(f"Operacion valida: not {operand_info.tipo} -> booleano")  # Registra accion.
            return result  # Devuelve el resultado semantico.

        self.error(op_token, f"Operador unario no soportado: '{operator}'.")  # Reporta operador invalido.

    def apply_binary_operator(self, left_info, op_token, right_info):  # Valida operador binario.
        operator = op_token[1]  # Extrae el operador.
        right_type = self._pop_type(op_token, right_info.valor)  # Saca tipo derecho.
        left_type = self._pop_type(op_token, left_info.valor)  # Saca tipo izquierdo.

        calculated_value = None  # Inicializa valor calculado de la operacion.
        expression_text = f"{left_info.valor} {operator} {right_info.valor}"  # Guarda texto de expresion.

        if operator in ["+", "-", "*", "/"]:  # Detecta operadores aritmeticos.
            if left_info.tipo != "entero" or right_info.tipo != "entero":  # Exige enteros.
                self.error(  # Reporta error de tipos.
                    op_token,  # Usa posicion del operador.
                    (  # Construye mensaje.
                        f"El operador '{operator}' requiere operandos enteros, "  # Explica regla.
                        f"pero recibio {left_info.tipo} y {right_info.tipo}."  # Muestra tipos recibidos.
                    ),  # Cierra mensaje.
                )  # Cierra error.
            if operator == "/" and right_info.valor_calculado == 0:  # Detecta division entre cero conocida.
                self.error(op_token, f"Division entre cero detectada en la expresion '{expression_text}'.")  # Reporta error.
            calculated_value = self._calculate_arithmetic(  # Calcula resultado si se conocen operandos.
                operator,  # Pasa operador.
                left_info.valor_calculado,  # Pasa valor izquierdo.
                right_info.valor_calculado,  # Pasa valor derecho.
            )  # Cierra calculo.
            if calculated_value is not None:  # Registra solo operaciones evaluables.
                self.arithmetic_results.append(  # Guarda resultado para mostrar en terminal.
                    f"{expression_text} = {self._format_value(calculated_value)}"  # Arma linea de resultado.
                )  # Cierra registro.
            result_type = "entero"  # Define resultado aritmetico.
        elif operator in ["<", ">"]:  # Detecta operadores relacionales.
            if left_info.tipo != "entero" or right_info.tipo != "entero":  # Exige enteros.
                self.error(  # Reporta error de tipos.
                    op_token,  # Usa posicion del operador.
                    (  # Construye mensaje.
                        f"El operador '{operator}' requiere operandos enteros, "  # Explica regla.
                        f"pero recibio {left_info.tipo} y {right_info.tipo}."  # Muestra tipos recibidos.
                    ),  # Cierra mensaje.
                )  # Cierra error.
            result_type = "booleano"  # Define resultado relacional.
        elif operator in ["==", "!="]:  # Detecta operadores de igualdad.
            if left_info.tipo != right_info.tipo:  # Exige tipos iguales.
                self.error(  # Reporta error de tipos.
                    op_token,  # Usa posicion del operador.
                    (  # Construye mensaje.
                        f"El operador '{operator}' requiere operandos del mismo tipo, "  # Explica regla.
                        f"pero recibio {left_info.tipo} y {right_info.tipo}."  # Muestra tipos recibidos.
                    ),  # Cierra mensaje.
                )  # Cierra error.
            result_type = "booleano"  # Define resultado de comparacion.
        elif operator in ["and", "or"]:  # Detecta operadores logicos.
            if left_info.tipo != "booleano" or right_info.tipo != "booleano":  # Exige booleanos.
                self.error(  # Reporta error de tipos.
                    op_token,  # Usa posicion del operador.
                    (  # Construye mensaje.
                        f"El operador '{operator}' requiere operandos booleanos, "  # Explica regla.
                        f"pero recibio {left_info.tipo} y {right_info.tipo}."  # Muestra tipos recibidos.
                    ),  # Cierra mensaje.
                )  # Cierra error.
            result_type = "booleano"  # Define resultado logico.
        else:  # Maneja operadores no permitidos.
            self.error(op_token, f"Operador binario no soportado: '{operator}'.")  # Reporta operador desconocido.

        result = ExpressionInfo(  # Crea resultado de la operacion.
            result_type,  # Guarda el tipo resultante.
            expression_text,  # Guarda texto de expresion.
            calculated_value,  # Guarda resultado calculado si existe.
        )  # Cierra resultado.
        self._push_type(result.tipo, result.valor)  # Mete el tipo resultante en la pila.
        self.actions.append(  # Registra accion semantica.
            f"Operacion valida: {left_info.tipo} {operator} {right_info.tipo} -> {result_type}"  # Describe la regla aplicada.
        )  # Cierra registro.
        return result  # Devuelve resultado semantico.

    def validate_assignment(self, name_token, expression_info, value_repr):  # Valida una asignacion.
        symbol = self.require_variable(name_token)  # Busca la variable destino.
        name = name_token[1]  # Extrae el nombre destino.

        if symbol.tipo != expression_info.tipo:  # Compara tipos destino y origen.
            self.error(  # Reporta incompatibilidad.
                name_token,  # Usa posicion del identificador.
                (  # Construye mensaje.
                    f"No se puede asignar una expresion de tipo {expression_info.tipo} "  # Explica tipo origen.
                    f"a la variable '{name}' de tipo {symbol.tipo}."  # Explica tipo destino.
                ),  # Cierra mensaje.
            )  # Cierra error.

        symbol.valor = value_repr  # Actualiza el valor textual.
        symbol.valor_calculado = expression_info.valor_calculado  # Actualiza valor calculado si existe.
        self.actions.append(  # Registra accion valida.
            f"Asignacion valida: {name} ({symbol.tipo}) = {value_repr} ({expression_info.tipo})"  # Describe asignacion.
        )  # Cierra registro.

    def validate_condition(self, keyword_token, expression_info):  # Valida condicion de control.
        if expression_info.tipo != "booleano":  # Exige tipo booleano.
            self.error(  # Reporta condicion invalida.
                keyword_token,  # Usa posicion de la palabra de control.
                (  # Construye mensaje.
                    f"La condicion de '{keyword_token[1]}' debe ser booleana, "  # Explica regla.
                    f"pero recibio {expression_info.tipo}."  # Muestra tipo recibido.
                ),  # Cierra mensaje.
            )  # Cierra error.

        self.actions.append(  # Registra condicion valida.
            f"Condicion valida en '{keyword_token[1]}': {expression_info.valor} -> booleano"  # Describe condicion.
        )  # Cierra registro.

    def validate_print(self, function_token, expression_info):  # Valida argumento de impresion.
        function_name = function_token[1]  # Extrae nombre de funcion.
        if function_name != "imprimir":  # Verifica que solo exista imprimir.
            self.error(function_token, "La unica funcion de impresion permitida es 'imprimir'.")  # Reporta funcion invalida.

        self.actions.append(  # Registra funcion valida.
            f"Funcion valida: {function_name}({expression_info.tipo})"  # Describe llamada valida.
        )  # Cierra registro.

    def write_symbol_table(self, path):  # Escribe la tabla de simbolos.
        with open(path, "w") as file:  # Abre el archivo de salida.
            for name, info in self.symbol_table.items():  # Recorre simbolos.
                file.write(  # Escribe una entrada.
                    f"{name} : tipo={info.tipo}, valor={info.valor}, "  # Escribe nombre, tipo y valor.
                    f"linea={info.linea}, columna={info.columna}\n"  # Escribe ubicacion.
                )  # Cierra escritura.

    def write_report(self, path):  # Escribe el reporte semantico.
        with open(path, "w") as file:  # Abre el archivo de reporte.
            file.write("ANALISIS SEMANTICO EXITOSO\n\n")  # Escribe encabezado.
            file.write("TABLA DE SIMBOLOS\n")  # Escribe seccion de simbolos.
            for name, info in self.symbol_table.items():  # Recorre simbolos.
                file.write(  # Escribe simbolo formateado.
                    f"- {name}: tipo={info.tipo}, valor={info.valor}, "  # Escribe datos principales.
                    f"linea={info.linea}, columna={info.columna}\n"  # Escribe ubicacion.
                )  # Cierra escritura.

            file.write("\nACCIONES SEMANTICAS\n")  # Escribe seccion de acciones.
            for action in self.actions:  # Recorre acciones validas.
                file.write(f"- {action}\n")  # Escribe una accion.

            file.write("\nPILA SEMANTICA\n")  # Escribe seccion de pila.
            for trace in self.stack_trace:  # Recorre movimientos de pila.
                file.write(f"- {trace}\n")  # Escribe un movimiento.
