; Fuente ensamblable para MASM/TASM en DOSBox.
; Ejemplo TASM: TASM PROMEDIO_4_UNIDADES_DOSBOX.ASM
;             TLINK PROMEDIO_4_UNIDADES_DOSBOX.OBJ
; Ejecutar:   PROMEDIO_4_UNIDADES_DOSBOX.EXE
INCLUDE libreria.lib
.MODEL SMALL
.STACK 100h

.DATA
msg1 DB 'Ingresa la calificacion de U1 (0-100): $'
msg2 DB 0Dh,0Ah,'Ingresa la calificacion de U2 (0-100): $'
msg3 DB 0Dh,0Ah,'Ingresa la calificacion de U3 (0-100): $'
msg4 DB 0Dh,0Ah,'Ingresa la calificacion de U4 (0-100): $'
msgProm DB 0Dh,0Ah,'Promedio: $'
msgPasa DB 0Dh,0Ah,'Felicidades, pasaste!!$'
msgNoPasa DB 0Dh,0Ah,'Suerte para la proxima!!$'

u1 DW ?
u2 DW ?
u3 DW ?
u4 DW ?
promedio DW ?

.CODE
MAIN PROC
    MOV AX, @DATA
    MOV DS, AX
	
	marco 2, 76, 1, 20, '~'

    ; Leer y guardar calificacion de U1
    LEA DX, msg1
    MOV AH, 9
    INT 21h
    CALL LEER_NUMERO
    MOV u1, AX

    ; Leer y guardar calificacion de U2
    LEA DX, msg2
    MOV AH, 9
    INT 21h
    CALL LEER_NUMERO
    MOV u2, AX

    ; Leer y guardar calificacion de U3
    LEA DX, msg3
    MOV AH, 9
    INT 21h
    CALL LEER_NUMERO
    MOV u3, AX

    ; Leer y guardar calificacion de U4
    LEA DX, msg4
    MOV AH, 9
    INT 21h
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

    ; Mostrar el promedio
    LEA DX, msgProm
    MOV AH, 9
    INT 21h
    MOV AX, promedio
    CALL IMPRIMIR_NUMERO

    ; Aprobar si el promedio es mayor que 69
    MOV AX, promedio
    CMP AX, 70
    JAE APROBADO

    LEA DX, msgNoPasa
    MOV AH, 9
    INT 21h
    JMP FIN

APROBADO:
    LEA DX, msgPasa
    MOV AH, 9
    INT 21h

FIN:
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

