# PINES.md · Archivo de pines

Igual a la netlist de la PCB INCLINA v2.0 (`hardware/netlist.csv`) y a `firmware/INCLINA_juego/config.h`.
Microcontrolador: **Waveshare RP2350-Plus**.

| Señal | GPIO | Pin de la RP2350-Plus | Va a | En el código |
| --- | --- | --- | --- | --- |
| Datos de la matriz | GP2 | 4 | U3 pin 2 → pin 3 → R1 330 Ω → J1.2 DIN | `PIN_LED_DATA 2` |
| I2C SDA | GP4 | 6 | U2.4 SDA del GY-521 | `PIN_SDA 4` |
| I2C SCL | GP5 | 7 | U2.3 SCL del GY-521 | `PIN_SCL 5` |
| INT del MPU6050 | GP6 | 9 | INT (no se usa en el juego) | — |
| Botón MENÚ | GP14 | 19 | SW1 a GND (pull-up interno) | `PIN_MENU 14` |
| Botón START | GP15 | 20 | SW2 a GND (pull-up interno) | `PIN_START 15` |
| Vibrador | GP16 | 21 | J2.2 IN del módulo vibrador | `PIN_VIBRA 16` |
| Buzzer | GP17 | 22 | R2 1 kΩ → base de Q1 → BZ1 | `PIN_BUZZER 17` |
| Batería | GP26 / ADC0 | 31 | Divisor R3/R4 100 k / 100 k de VBAT_SW (VBAT_SENSE) | `PIN_VBAT 26` |
| 3,3 V | 3V3_OUT | 36 | VCC del GY-521 | — |
| GND | GND | 3, 8, 13, 18, 23, 28, 38 | Plano de masa | — |

La batería entra a la RP2350-Plus por su conector MX1.25 (J5), no por VSYS.

## Conectores

| Conector | Pines |
| --- | --- |
| J1 MATRIZ | 1 +5V · 2 DIN · 3 GND → matriz V · DI · G |
| J2 VIBRA | 1 +5V · 2 IN · 3 GND |
| J3 BAT | 1 VBAT · 2 GND |
| J4 elevador (HW-668) | 1 VIN+ · 2 VIN− · 3 VOUT+ (5,0 V) · 4 VOUT− |
| J5 PLACA_MX1.25 | Cable soldado: 1 VBAT_SW · 2 GND → conector de batería de la RP2350-Plus |
