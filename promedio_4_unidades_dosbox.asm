; Fuente ensamblable para MASM/TASM/EMU8086 en DOSBox.
INCLUDE libreria.lib
.MODEL SMALL
.STACK 100h

.DATA
msg1      DB 'Ingresa la calificacion de U1 (0-100): $'
msg2      DB 'Ingresa la calificacion de U2 (0-100): $'
msg3      DB 'Ingresa la calificacion de U3 (0-100): $'
msg4      DB 'Ingresa la calificacion de U4 (0-100): $'
msgProm   DB 'Promedio: $'
msgPasa   DB 'Felicidades, pasaste!!$'
msgNoPasa DB 'Suerte para la proxima!!$'

u1 DW ?
u2 DW ?
u3 DW ?
u4 DW ?
promedio DW ?

.CODE
MAIN PROC
    MOV AX, @DATA
    MOV DS, AX

    ; Dibujar marco (xi=2, xf=76, yi=1, yf=20)
    marco 2, 76, 1, 20, '~'

    ; Leer y guardar calificacion de U1 (x=5, y=3)
    gotoxy 5, 3
    muestra msg1
    CALL LEER_NUMERO
    MOV u1, AX

    ; Leer y guardar calificacion de U2 (x=5, y=5)
    gotoxy 5, 5
    muestra msg2
    CALL LEER_NUMERO
    MOV u2, AX

    ; Leer y guardar calificacion de U3 (x=5, y=7)
    gotoxy 5, 7
    muestra msg3
    CALL LEER_NUMERO
    MOV u3, AX

    ; Leer y guardar calificacion de U4 (x=5, y=9)
    gotoxy 5, 9
    muestra msg4
    CALL LEER_NUMERO
    MOV u4, AX

    ; Calcular el promedio entero
    MOV AX, u1
    ADD AX, u2
    ADD AX, u3
    ADD AX, u4
    MOV BL, 4
    DIV BL              ; AX / BL: cociente en AL, residuo en AH
    XOR AH, AH
    MOV promedio, AX

    ; Mostrar el promedio (x=5, y=12)
    gotoxy 5, 12
    muestra msgProm
    MOV AX, promedio
    CALL IMPRIMIR_NUMERO

    ; Posicionar cursor para el resultado final (x=5, y=14)
    gotoxy 5, 14

    ; Aprobar si el promedio es mayor que 69
    MOV AX, promedio
    CMP AX, 70
    JAE APROBADO

    muestra msgNoPasa
    JMP FIN

APROBADO:
    muestra msgPasa

FIN:
    ; Mover cursor debajo del marco antes de salir
    gotoxy 0, 21
    MOV AH, 4Ch
    INT 21h
MAIN ENDP

; Lee un numero decimal de hasta 3 digitos.
; Termina al presionar Enter y devuelve el valor en AX.
LEER_NUMERO PROC
    XOR BX, BX

LEER_CARACTER:
    MOV AH, 1
    INT 21h

    CMP AL, 0Dh
    JE FIN_LECTURA

    CMP AL, '0'
    JB LEER_CARACTER
    CMP AL, '9'
    JA LEER_CARACTER

    SUB AL, '0'
    XOR AH, AH
    MOV CX, AX          ; Guardar el digito

    MOV AX, BX
    MOV DX, 10
    MUL DX              ; AX = valor acumulado * 10
    ADD AX, CX
    MOV BX, AX
    JMP LEER_CARACTER

FIN_LECTURA:
    MOV AX, BX
    RET
LEER_NUMERO ENDP

; Imprime el numero decimal sin signo que recibe en AX.
IMPRIMIR_NUMERO PROC
    XOR CX, CX
    MOV BX, 10

DIVIDIR:
    XOR DX, DX
    DIV BX
    PUSH DX
    INC CX
    CMP AX, 0
    JNE DIVIDIR

IMPRIMIR_DIGITO:
    POP DX
    ADD DL, '0'
    MOV AH, 2
    INT 21h
    LOOP IMPRIMIR_DIGITO
    RET
IMPRIMIR_NUMERO ENDP

END MAIN
