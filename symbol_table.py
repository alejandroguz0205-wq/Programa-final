symbol_table = {}  # Guarda variables declaradas en una tabla global.


def declare_variable(tipo, nombre, valor):  # Declara o actualiza una variable.
    symbol_table[nombre] = (tipo, valor)  # Guarda tipo y valor usando el nombre como llave.


def save_symbol_table():  # Guarda la tabla global en un archivo.
    with open("progfte.tab", "w") as file:  # Abre el archivo de salida.
        for name, data in symbol_table.items():  # Recorre cada simbolo guardado.
            file.write(f"{name}: {data}\n")  # Escribe una variable por linea.
