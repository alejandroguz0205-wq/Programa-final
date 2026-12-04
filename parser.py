from semantic_analyzer import ExpressionInfo, SemanticAnalyzer  # Importa las reglas semanticas.


class NodoAST:  # Representa un nodo del arbol sintactico.
    def __init__(self, valor, hijos=None, tipo=None):  # Inicializa el nodo del AST.
        self.valor = valor  # Guarda el simbolo, lexema u operador del nodo.
        self.hijos = hijos if hijos else []  # Guarda los nodos hijos.
        self.tipo = tipo  # Guarda el tipo semantico inferido.

    def prefijo(self):  # Genera recorrido prefijo.
        res = [str(self.valor)]  # Agrega primero el valor del nodo.
        for hijo in self.hijos:  # Recorre los hijos del nodo.
            res += hijo.prefijo()  # Agrega el recorrido prefijo del hijo.
        return res  # Devuelve la lista del recorrido.

    def infijo(self):  # Genera recorrido infijo.
        if not self.hijos:  # Detecta nodos hoja.
            return [str(self.valor)]  # Devuelve el valor de la hoja.

        if self.valor == ";":  # Detecta el nodo raiz o bloque.
            res = []  # Crea la lista del recorrido.
            for hijo in self.hijos:  # Recorre cada sentencia o declaracion.
                res += hijo.infijo()  # Agrega el recorrido infijo del hijo.
                res.append(";")  # Agrega separador visual de sentencia.
            return res  # Devuelve el recorrido del bloque.

        if self.valor == "not":  # Detecta operador unario logico.
            return ["not"] + self.hijos[0].infijo()  # Devuelve not antes del operando.

        res = []  # Crea la lista del recorrido.
        if len(self.hijos) >= 1:  # Verifica si hay hijo izquierdo.
            res += self.hijos[0].infijo()  # Agrega el lado izquierdo.

        res.append(str(self.valor))  # Agrega el operador o nodo actual.

        if len(self.hijos) >= 2:  # Verifica si hay hijo derecho.
            res += self.hijos[1].infijo()  # Agrega el lado derecho.

        return res  # Devuelve el recorrido infijo.

    def posfijo(self):  # Genera recorrido posfijo.
        res = []  # Crea la lista del recorrido.
        for hijo in self.hijos:  # Recorre los hijos del nodo.
            res += hijo.posfijo()  # Agrega el recorrido posfijo del hijo.
        res.append(str(self.valor))  # Agrega el valor del nodo al final.
        return res  # Devuelve la lista del recorrido.


class Parser:  # Analiza tokens y construye el AST.
    def __init__(self, tokens):  # Inicializa el parser.
        self.tokens = tokens  # Guarda la lista de tokens.
        self.pos = 0  # Guarda la posicion actual en la lista.
        self.semantic = SemanticAnalyzer()  # Crea el analizador semantico.
        self.symbol_table = self.semantic.symbol_table  # Expone la tabla semantica.

    def peek(self, offset=0):  # Consulta un token sin consumirlo.
        index = self.pos + offset  # Calcula la posicion a consultar.
        return self.tokens[index] if index < len(self.tokens) else ("EOF", "EOF", 0, 0)  # Devuelve token o EOF.

    def error(self, msg):  # Genera un error sintactico.
        token = self.peek()  # Obtiene el token actual.
        raise SyntaxError(f"Error Sintactico en linea {token[2]}, col {token[3]}: {msg}")  # Lanza el error.

    def match(self, tipo, valor=None):  # Consume un token esperado.
        token = self.peek()  # Obtiene el token actual.
        if token[0] == tipo and (valor is None or token[1] == valor):  # Verifica tipo y valor esperado.
            self.pos += 1  # Avanza al siguiente token.
            return token  # Devuelve el token consumido.

        expected = tipo if valor is None else valor  # Prepara el texto esperado.
        self.error(f"Se esperaba '{expected}' pero se encontro '{token[1]}'")  # Reporta la diferencia.

    def parse(self):  # Reconoce todo el programa.
        self.match("KEYWORD", "pf2025")  # Consume la palabra inicial.
        self.match("ID")  # Consume el nombre del programa.

        self.match("KEYWORD", "decl")  # Consume el inicio de declaraciones.
        declaration_nodes = []  # Guarda nodos de declaraciones.
        while self.peek()[1] in ["entero", "cadena", "booleano"]:  # Repite mientras haya tipos.
            declaration_nodes.append(self.declaracion())  # Procesa una declaracion.

        if self.peek()[1] == "leer":  # Detecta lectura opcional.
            self.match("KEYWORD", "leer")  # Consume leer.
            self.match("LPAREN")  # Consume parentesis de apertura.
            self.match("RPAREN")  # Consume parentesis de cierre.
            self.match("SEMICOLON")  # Consume punto y coma.

        self.match("KEYWORD", "inicio")  # Consume el inicio del cuerpo.

        statement_nodes = []  # Guarda nodos de sentencias.
        while self.peek()[1] != "fin" and self.peek()[0] != "EOF":  # Lee hasta fin o EOF.
            statement_nodes.append(self.sentencia())  # Procesa una sentencia.

        self.match("KEYWORD", "fin")  # Consume el cierre del programa.
        return NodoAST(";", declaration_nodes + statement_nodes)  # Devuelve la raiz del AST.

    def declaracion(self):  # Procesa una declaracion de variable.
        type_token = self.match("KEYWORD")  # Consume el tipo declarado.
        name_token = self.match("ID")  # Consume el nombre de variable.
        self.semantic.declare_variable(type_token, name_token)  # Registra la variable.

        children = [NodoAST(name_token[1], tipo=type_token[1])]  # Crea el nodo del identificador.

        if self.peek()[0] == "ASSIGN":  # Detecta inicializacion.
            self.match("ASSIGN")  # Consume el signo igual.
            value_node, value_info = self.expresion()  # Procesa la expresion inicial.
            value_repr = self.expr_to_text(value_node)  # Convierte la expresion a texto.
            self.semantic.validate_assignment(name_token, value_info, value_repr)  # Valida tipo de inicializacion.
            self.semantic.finish_expression(name_token, f"inicializacion de {name_token[1]}")  # Limpia la pila semantica.
            children.append(value_node)  # Agrega el valor al AST.

        self.match("SEMICOLON")  # Consume punto y coma.
        return NodoAST("=", children, tipo=type_token[1])  # Devuelve nodo de declaracion.

    def sentencia(self):  # Procesa una sentencia del cuerpo.
        token = self.peek()  # Consulta el token actual.

        if token[1] == "imprimir":  # Detecta la unica funcion de impresion.
            return self.sentencia_imprimir()  # Procesa impresion.
        if token[1] == "si":  # Detecta sentencia condicional.
            return self.sentencia_si()  # Procesa condicion.
        if token[1] in ["mientras", "while"]:  # Detecta sentencia de bucle.
            return self.sentencia_mientras()  # Procesa bucle.
        if token[0] == "ID" and self.peek(1)[0] == "LPAREN":  # Detecta llamada no soportada.
            self.error("Funcion no reconocida. Usa 'imprimir(...)' para mostrar cualquier tipo.")  # Reporta funcion invalida.
        if token[0] == "ID":  # Detecta asignacion por identificador.
            return self.sentencia_asignacion()  # Procesa asignacion.

        raise SyntaxError(f"Sentencia no reconocida: {token[1]}")  # Reporta sentencia invalida.

    def sentencia_asignacion(self):  # Procesa asignacion a variable.
        name_token = self.match("ID")  # Consume el identificador destino.
        self.semantic.require_variable(name_token)  # Verifica que exista.
        self.match("ASSIGN")  # Consume el signo igual.

        expression_node, expression_info = self.expresion()  # Procesa la expresion derecha.
        value_repr = self.expr_to_text(expression_node)  # Convierte la expresion a texto.
        self.semantic.validate_assignment(name_token, expression_info, value_repr)  # Valida compatibilidad de tipos.
        self.semantic.finish_expression(name_token, f"asignacion de {name_token[1]}")  # Limpia la pila semantica.

        self.match("SEMICOLON")  # Consume punto y coma.
        return NodoAST("=", [NodoAST(name_token[1]), expression_node], tipo=expression_info.tipo)  # Devuelve nodo de asignacion.

    def sentencia_si(self):  # Procesa una sentencia si.
        keyword_token = self.match("KEYWORD", "si")  # Consume la palabra si.
        self.match("LPAREN")  # Consume parentesis de apertura.

        condition_node, condition_info = self.expresion()  # Procesa la condicion.
        self.semantic.validate_condition(keyword_token, condition_info)  # Exige condicion booleana.
        self.semantic.finish_expression(keyword_token, "condicion de si")  # Limpia la pila de condicion.

        self.match("RPAREN")  # Consume parentesis de cierre.
        if_body = self.sentencia()  # Procesa el cuerpo verdadero.
        children = [condition_node, if_body]  # Agrupa condicion y cuerpo.

        if self.peek()[1] == "sino":  # Detecta rama alternativa.
            self.match("KEYWORD", "sino")  # Consume sino.
            else_body = self.sentencia()  # Procesa cuerpo alternativo.
            children.append(else_body)  # Agrega la rama al AST.
            return NodoAST("sino", children)  # Devuelve nodo con rama sino.

        return NodoAST("si", children)  # Devuelve nodo sin rama sino.

    def sentencia_mientras(self):  # Procesa una sentencia de bucle.
        keyword_token = self.peek()  # Guarda la palabra del bucle.
        if keyword_token[1] == "mientras":  # Detecta forma en espanol.
            self.match("KEYWORD", "mientras")  # Consume mientras.
        else:  # Usa la forma alternativa.
            self.match("KEYWORD", "while")  # Consume while.

        self.match("LPAREN")  # Consume parentesis de apertura.
        condition_node, condition_info = self.expresion()  # Procesa la condicion del bucle.
        self.semantic.validate_condition(keyword_token, condition_info)  # Exige condicion booleana.
        self.semantic.finish_expression(keyword_token, f"condicion de {keyword_token[1]}")  # Limpia la pila.
        self.match("RPAREN")  # Consume parentesis de cierre.

        body = self.sentencia()  # Procesa el cuerpo del bucle.
        return NodoAST("mientras", [condition_node, body])  # Devuelve nodo de bucle.

    def sentencia_imprimir(self):  # Procesa una funcion de impresion.
        function_token = self.match("KEYWORD", "imprimir")  # Consume la unica funcion de impresion.
        self.match("LPAREN")  # Consume parentesis de apertura.

        content_node, content_info = self.expresion()  # Procesa el argumento.
        self.semantic.validate_print(function_token, content_info)  # Valida tipo del argumento.
        self.semantic.finish_expression(function_token, f"argumento de {function_token[1]}")  # Limpia la pila.

        self.match("RPAREN")  # Consume parentesis de cierre.
        self.match("SEMICOLON")  # Consume punto y coma.
        return NodoAST(function_token[1], [content_node], tipo=content_info.tipo)  # Devuelve nodo de impresion.

    def expresion(self):  # Procesa una expresion.
        left_node, left_info = self.termino()  # Procesa el primer termino.
        operators = [  # Define operadores binarios aceptados.
            "PLUS",  # Suma.
            "MINUS",  # Resta.
            "MULT",  # Multiplicacion.
            "DIV",  # Division.
            "MENORQ",  # Menor que.
            "MAYORQ",  # Mayor que.
            "IGUAL",  # Igualdad.
            "DIFERENTE",  # Diferencia.
        ]  # Cierra lista de operadores.

        while self.peek()[0] in operators or self.peek()[1] in ["and", "or"]:  # Lee operadores consecutivos.
            op_token = self.match(self.peek()[0])  # Consume el operador actual.

            if self.peek()[0] in operators:  # Detecta doble operador sintactico.
                self.error(f"Doble operador detectado: {op_token[1]}{self.peek()[1]}")  # Reporta el doble operador.

            right_node, right_info = self.termino()  # Procesa el termino derecho.
            result_info = self.semantic.apply_binary_operator(left_info, op_token, right_info)  # Valida la operacion.
            left_node = NodoAST(op_token[1], [left_node, right_node], tipo=result_info.tipo)  # Crea nodo operador.
            left_info = result_info  # Actualiza el tipo acumulado.

        return left_node, left_info  # Devuelve nodo y tipo de expresion.

    def termino(self):  # Procesa un termino de expresion.
        token = self.peek()  # Consulta el token actual.

        if token[0] in ["NUMBER", "ID", "STRING"]:  # Detecta numero, variable o cadena.
            self.pos += 1  # Consume el token.
            info = self.semantic.literal(token)  # Infiere el tipo del literal o variable.
            return NodoAST(token[1], tipo=info.tipo), info  # Devuelve nodo y tipo.

        if token[0] == "KEYWORD" and token[1] in ["verdadero", "falso"]:  # Detecta literal booleano.
            self.pos += 1  # Consume el token booleano.
            info = self.semantic.literal(token)  # Crea informacion semantica.
            return NodoAST(token[1], tipo=info.tipo), info  # Devuelve nodo booleano.

        if token[0] == "KEYWORD" and token[1] == "not":  # Detecta operador unario not.
            op_token = self.match("KEYWORD", "not")  # Consume not.
            operand_node, operand_info = self.termino()  # Procesa el operando.
            result_info = self.semantic.apply_unary_operator(op_token, operand_info)  # Valida el operador.
            return NodoAST("not", [operand_node], tipo=result_info.tipo), result_info  # Devuelve nodo not.

        if token[0] == "LPAREN":  # Detecta expresion entre parentesis.
            self.match("LPAREN")  # Consume parentesis de apertura.
            if self.peek()[0] == "LPAREN":  # Detecta parentesis doble no permitido.
                self.error("Doble parentesis '(' detectado")  # Reporta error sintactico.
            expression_node, expression_info = self.expresion()  # Procesa expresion interna.
            self.match("RPAREN")  # Consume parentesis de cierre.
            grouped_info = ExpressionInfo(  # Conserva parentesis para reportes semanticos.
                expression_info.tipo,  # Mantiene el tipo original.
                f"({expression_info.valor})",  # Guarda representacion agrupada.
                expression_info.valor_calculado,  # Mantiene valor calculado.
            )  # Cierra informacion agrupada.
            return expression_node, grouped_info  # Devuelve la expresion interna.

        self.error(f"Elemento no reconocido en expresion: {token[1]}")  # Reporta termino invalido.

    def expr_to_text(self, node):  # Convierte un nodo de expresion a texto.
        return " ".join(node.infijo())  # Une el recorrido infijo.

    def save_symbol_table(self):  # Guarda la tabla de simbolos.
        self.semantic.write_symbol_table("progfte.sym")  # Escribe progfte.sym.

    def save_semantic_report(self):  # Guarda el reporte semantico.
        self.semantic.write_report("progfte.sem")  # Escribe progfte.sem.
