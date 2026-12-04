def clean_code(code):  # Limpia el codigo fuente recibido.
    lines = code.split("\n")  # Divide el codigo en lineas.
    clean = []  # Guarda las lineas sin comentarios ni vacios.

    for line in lines:  # Recorre cada linea del codigo.
        line = line.split("//")[0]  # Quita comentarios de una linea.

        if line.strip():  # Verifica que la linea tenga contenido.
            clean.append(line.strip())  # Guarda la linea sin espacios extremos.

    return "".join(clean).replace(" ", "")  # Une todo y elimina espacios restantes.
