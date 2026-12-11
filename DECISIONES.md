# DECISIONES.md · Trazabilidad de INCLINA

Cada decisión de diseño apunta al requisito que la justifica (README, sección 2) y a la razón que la respalda.
Las decisiones técnicas de la placa están en [`hardware/DECISIONES_PCB.md`](hardware/DECISIONES_PCB.md).

## Forma y agarre

| # | Decisión | Requisito | Razón |
| --- | --- | --- | --- |
| D1 | Asas tipo volante a cada lado | R1 agarre | Las manos quedan a los lados, fuera de la pantalla, e inclinar es el mismo gesto que girar un volante |
| D2 | Asa de 20 × 18 mm con cantos a 45° y tramo recto de 60 mm | R1 agarre | Calza con una palma de 60 a 68 mm; los dedos la rodean sin esfuerzo |
| D3 | Hueco de 20 mm entre el asa y la pared | R1 agarre | Los dedos entran detrás del asa sin rozar |
| D4 | Asas atornilladas (2 M3 cada una) | R1, R3 | Se pueden reimprimir en TPU o con otra forma sin reimprimir la base |
| D5 | Cuerpo de 120 × 120 × 50 mm | R6 autonomía | Lo mínimo para la PCB de 90 × 90, la batería de 3000 mAh y la pila de alturas (plano 2) |
| D6 | Esquinas de radio 10 y cantos con chaflán | R7 seguridad | Usuario de 5 a 9 años: sin aristas |

## Pantalla

| # | Decisión | Requisito | Razón |
| --- | --- | --- | --- |
| D7 | Pantalla hundida 3 mm bajo el borde de la pared | R3 caídas | Boca abajo, la consola apoya en el borde y no en la pantalla |
| D8 | Rejilla de celdas de 8 × 8 mm y difusor blanco de 1 mm | R4 visibilidad | Cada LED queda en su celda: la bolita se ve como un cuadro nítido |
| D9 | Matriz atornillada entre rejilla y marco (4 M2 × 10) y tope de 1,4 mm | R3 caídas | Un golpe no la suelta; si se aprieta, el marco apoya en la placa antes de doblar la matriz |
| D10 | Brillo 25 de 255 y tope de 300 mA por software | R6 autonomía | Peor caso 64 LED × 60 mA = 3,8 A; con el tope, la batería y el elevador trabajan holgados |

## Controles

| # | Decisión | Requisito | Razón |
| --- | --- | --- | --- |
| D11 | Se juega inclinando (MPU6050), sin flechas | R1, R5 | Un solo gesto; con las manos en las asas no hace falta alcanzar botones (pulgar ≈ 39 mm) |
| D12 | Teclas de Ø11,8 que sobresalen 2 mm, en tubo guía | R5 teclas | El dedo la encuentra sin mirar y no se ladea; se usan antes de jugar |
| D13 | Íconos en relieve (barras en MENÚ, triángulo en START) y colores distintos | R5 sin texto | Muchos niños de 5 años aún no leen; no depende solo del color |
| D14 | Interruptor deslizante con perilla roja | R2 encender solo | Deslizar es más claro que mantener apretado; la perilla contrasta con la base |
| D15 | Calibración al encender y con MENÚ | R2 uso sin ayuda | Si se enciende inclinada, MENÚ la recalibra sin un adulto |

## Energía y seguridad

| # | Decisión | Requisito | Razón |
| --- | --- | --- | --- |
| D16 | LiPo de 3000 mAh en bolsillo bajo la PCB | R6 autonomía | Estimado ≈ 4 h de juego |
| D17 | Aviso de batería baja (esquina roja) con histéresis | R6 | Umbrales 3,40 / 3,25 V; `CORTE_POR_BATERIA` permite detener el juego bajo 3,10 V |
| D18 | Tapa con 4 tornillos M2 avellanados | R7 no se abre | Sin piezas sueltas ni batería al alcance del niño |
| D19 | Teclas atrapadas por su tope y perilla pegada a su barra | R7 piezas pequeñas | Nada se desprende |

## Juego

| # | Decisión | Requisito | Razón |
| --- | --- | --- | --- |
| D20 | 10 niveles de dificultad creciente y progreso guardado | Motivación | Cada nivel desbloquea el siguiente; el avance queda al apagar |
| D21 | Tres modos: Clásico, Contrarreloj (30 s), A oscuras | Rejugabilidad | El mismo laberinto se vuelve a jugar con otro desafío |
| D22 | Sonido y vibración al ganar o chocar | R5 sin leer | La respuesta se entiende sin texto |

## Cambios aplicados durante el diseño

| # | Lo observado | Cambio aplicado |
| --- | --- | --- |
| C1 | Una caja sola era incómoda para una mano chica y las manos tapaban la pantalla | Asas tipo volante de 20 mm a los lados |
| C2 | Un botón que se mantiene apretado confunde | Interruptor deslizante con perilla roja visible |
| C3 | La matriz quedaba expuesta a golpes | Pantalla hundida 3 mm, atornillada y con difusor apoyado cada 8 mm |
| C4 | Las curvas no salían bien en la impresora FDM | Chaflanes a 45° y piezas que se imprimen sin soportes |
| C5 | La imagen de la matriz salía girada en la placa montada | Ajuste `ROTAR_PANTALLA` en el firmware, sin desarmar la tapa |
| C6 | La matriz exigía mucha corriente a la batería | Brillo de 40 a 25 y tope de 500 a 300 mA |
