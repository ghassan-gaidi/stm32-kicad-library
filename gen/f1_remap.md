# STM32F1 AFIO remap map

- Source: [RM0008](https://www.st.com/resource/en/reference_manual/cd00171190-stm32f101xx-stm32f102xx-stm32f103xx-stm32f105xx-and-stm32f107xx-advanced-armbased-32bit-mcus-stmicroelectronics.pdf) (Rev 21 (February 2021))
- License: (c) STMicroelectronics, no license stated; factual register mapping only
- Attached to: 58 canonical STM32F1 MCU documents

## Registers

| Register | Offset | Reset |
|---|---|---|
| AFIO_MAPR | 0x04 | 0x00000000 |
| AFIO_MAPR2 | 0x1C | 0x00000000 |

## Remap fields

### SPI1_REMAP

AFIO_MAPR offset 0x04, bits 0 (1 bit)

Scope: all F1 devices

- `0` no remap: PA4=SPI1_NSS, PA5=SPI1_SCK, PA6=SPI1_MISO, PA7=SPI1_MOSI
- `1` remap: PA15=SPI1_NSS, PB3=SPI1_SCK, PB4=SPI1_MISO, PB5=SPI1_MOSI

### I2C1_REMAP

AFIO_MAPR offset 0x04, bits 1 (1 bit)

Scope: all F1 devices (not available on 36-pin package, RM0008 Table 55)

- `0` no remap: PB6=I2C1_SCL, PB7=I2C1_SDA
- `1` remap: PB8=I2C1_SCL, PB9=I2C1_SDA

### USART1_REMAP

AFIO_MAPR offset 0x04, bits 2 (1 bit)

Scope: all F1 devices

- `0` no remap: PA9=USART1_TX, PA10=USART1_RX
- `1` remap: PB6=USART1_TX, PB7=USART1_RX

### USART2_REMAP

AFIO_MAPR offset 0x04, bits 3 (1 bit)

Scope: all F1 devices (remap available on 100-pin and 144-pin packages, RM0008 Table 53)

- `0` no remap: PA0=USART2_CTS, PA1=USART2_RTS, PA2=USART2_TX, PA3=USART2_RX, PA4=USART2_CK
- `1` remap: PD3=USART2_CTS, PD4=USART2_RTS, PD5=USART2_TX, PD6=USART2_RX, PD7=USART2_CK

### USART3_REMAP

AFIO_MAPR offset 0x04, bits 5:4 (2 bits)

Scope: all F1 devices (partial available 64/100/144-pin; full 100/144-pin, RM0008 Table 52)

- `00` no remap: PB10=USART3_TX, PB11=USART3_RX, PB12=USART3_CK, PB13=USART3_CTS, PB14=USART3_RTS
- `01` partial remap: PC10=USART3_TX, PC11=USART3_RX, PC12=USART3_CK, PB13=USART3_CTS, PB14=USART3_RTS
- `11` full remap: PD8=USART3_TX, PD9=USART3_RX, PD10=USART3_CK, PD11=USART3_CTS, PD12=USART3_RTS

### TIM1_REMAP

AFIO_MAPR offset 0x04, bits 7:6 (2 bits)

Scope: all F1 devices (full remap requires 100-pin or 144-pin package per RM0008 Table 46)

- `00` no remap: PA12=TIM1_ETR, PA8=TIM1_CH1, PA9=TIM1_CH2, PA10=TIM1_CH3, PA11=TIM1_CH4, PB12=TIM1_BKIN, PB13=TIM1_CH1N, PB14=TIM1_CH2N, PB15=TIM1_CH3N
- `01` partial remap: PA12=TIM1_ETR, PA8=TIM1_CH1, PA9=TIM1_CH2, PA10=TIM1_CH3, PA11=TIM1_CH4, PA6=TIM1_BKIN, PA7=TIM1_CH1N, PB0=TIM1_CH2N, PB1=TIM1_CH3N
- `11` full remap: PE7=TIM1_ETR, PE9=TIM1_CH1, PE11=TIM1_CH2, PE13=TIM1_CH3, PE14=TIM1_CH4, PE15=TIM1_BKIN, PE8=TIM1_CH1N, PE10=TIM1_CH2N, PE12=TIM1_CH3N

### TIM2_REMAP

AFIO_MAPR offset 0x04, bits 9:8 (2 bits)

Scope: all F1 devices except 36-pin package (RM0008 Table 45)

- `00` no remap: PA0=TIM2_CH1/TIM2_ETR, PA1=TIM2_CH2, PA2=TIM2_CH3, PA3=TIM2_CH4 (TIM2_CH1 and TIM2_ETR share PA0)
- `01` partial remap 1: PA15=TIM2_CH1/TIM2_ETR, PB3=TIM2_CH2, PA2=TIM2_CH3, PA3=TIM2_CH4 (TIM2_CH1 and TIM2_ETR share PA15)
- `10` partial remap 2: PA0=TIM2_CH1/TIM2_ETR, PA1=TIM2_CH2, PB10=TIM2_CH3, PB11=TIM2_CH4 (TIM2_CH1 and TIM2_ETR share PA0)
- `11` full remap: PA15=TIM2_CH1/TIM2_ETR, PB3=TIM2_CH2, PB10=TIM2_CH3, PB11=TIM2_CH4 (TIM2_CH1 and TIM2_ETR share PA15)

### TIM3_REMAP

AFIO_MAPR offset 0x04, bits 11:10 (2 bits)

Scope: all F1 devices (remap available on 64-pin, 100-pin and 144-pin packages, RM0008 Table 44)

- `00` no remap: PA6=TIM3_CH1, PA7=TIM3_CH2, PB0=TIM3_CH3, PB1=TIM3_CH4
- `10` partial remap: PB4=TIM3_CH1, PB5=TIM3_CH2, PB0=TIM3_CH3, PB1=TIM3_CH4
- `11` full remap: PC6=TIM3_CH1, PC7=TIM3_CH2, PC8=TIM3_CH3, PC9=TIM3_CH4

### TIM4_REMAP

AFIO_MAPR offset 0x04, bits 12 (1 bit)

Scope: all F1 devices (remap available on 100-pin and 144-pin packages, RM0008 Table 43)

- `0` no remap: PB6=TIM4_CH1, PB7=TIM4_CH2, PB8=TIM4_CH3, PB9=TIM4_CH4
- `1` full remap: PD12=TIM4_CH1, PD13=TIM4_CH2, PD14=TIM4_CH3, PD15=TIM4_CH4

### CAN_REMAP

AFIO_MAPR offset 0x04, bits 14:13 (2 bits)

Scope: all F1 devices with CAN (values and package availability per RM0008 Table 34)

- `00` no remap: PA11=CAN_RX/CAN1_RX, PA12=CAN_TX/CAN1_TX
- `10` remap to PB8/PB9: PB8=CAN_RX/CAN1_RX, PB9=CAN_TX/CAN1_TX
- `11` remap to PD0/PD1: PD0=CAN_RX/CAN1_RX, PD1=CAN_TX/CAN1_TX (100-pin/144-pin only, when PD0/PD1 are not remapped on OSC_IN/OSC_OUT)

### PD01_REMAP

AFIO_MAPR offset 0x04, bits 15 (1 bit)

Scope: 36-, 48- and 64-pin packages (RM0008 Section 9.3.2)

- `0` no remapping of PD0/PD1
- `1` PD0/PD1 remapped on OSC_IN/OSC_OUT: PD0=OSC_IN, PD1=OSC_OUT

### TIM5CH4_IREMAP

AFIO_MAPR offset 0x04, bits 16 (1 bit)

Scope: high-density value line devices (RM0008 Section 9.3.7)

- `0` TIM5_CH4 connected to PA3: TIM5_CH4=PA3
- `1` LSI internal clock connected to TIM5_CH4: TIM5_CH4=LSI internal clock

### ADC1_ETRGINJ_REMAP

AFIO_MAPR offset 0x04, bits 17 (1 bit)

Scope: high-density and XL-density devices (RM0008 Tables 38-41)

- `0` no remap: ADC1 injected external trigger=EXTI15
- `1` remap: ADC1 injected external trigger=TIM8_Channel4

### ADC1_ETRGREG_REMAP

AFIO_MAPR offset 0x04, bits 18 (1 bit)

Scope: high-density and XL-density devices (RM0008 Tables 38-41)

- `0` no remap: ADC1 regular external trigger=EXTI11
- `1` remap: ADC1 regular external trigger=TIM8_TRGO

### ADC2_ETRGINJ_REMAP

AFIO_MAPR offset 0x04, bits 19 (1 bit)

Scope: high-density and XL-density devices (RM0008 Tables 38-41)

- `0` no remap: ADC2 injected external trigger=EXTI15
- `1` remap: ADC2 injected external trigger=TIM8_Channel4

### ADC2_ETRGREG_REMAP

AFIO_MAPR offset 0x04, bits 20 (1 bit)

Scope: high-density and XL-density devices (RM0008 Tables 38-41)

- `0` no remap: ADC2 regular external trigger=EXTI11
- `1` remap: ADC2 regular external trigger=TIM8_TRGO

### SWJ_CFG

AFIO_MAPR offset 0x04, bits 26:24 (3 bits)

Scope: all F1 devices (RM0008 Table 37)

Note: Other bit combinations have no effect

- `000` Full SWJ (JTAG-DP + SW-DP) (Reset state: PA13 JTMS/SWDIO, PA14 JTCK/SWCLK, PA15 JTDI, PB3 JTDO/TRACESWO, PB4 NJTRST assigned)
- `001` Full SWJ (JTAG-DP + SW-DP) without NJTRST (PB4 free; PA13/PA14/PA15/PB3 assigned to debug)
- `010` JTAG-DP disabled and SW-DP enabled (PA13/PA14 assigned to SWD; PA15/PB3/PB4 free)
- `100` JTAG-DP disabled and SW-DP disabled (PA13/PA14/PA15/PB3/PB4 free)

### ETH_REMAP

AFIO_MAPR offset 0x04, bits 21 (1 bit)

Scope: connectivity line devices (RM0008 Table 58)

- `0` no remap: PA7=RX_DV/CRS_DV, PC4=RXD0, PC5=RXD1, PB0=RXD2, PB1=RXD3
- `1` remap: PD8=RX_DV/CRS_DV, PD9=RXD0, PD10=RXD1, PD11=RXD2, PD12=RXD3

### CAN2_REMAP

AFIO_MAPR offset 0x04, bits 22 (1 bit)

Scope: connectivity line devices (RM0008 Table 35)

- `0` no remap: PB12=CAN2_RX, PB13=CAN2_TX
- `1` remap: PB5=CAN2_RX, PB6=CAN2_TX

### MII_RMII_SEL

AFIO_MAPR offset 0x04, bits 23 (1 bit)

Scope: connectivity line devices

- `0` Ethernet MAC configured for MII PHY: Ethernet MAC PHY interface=MII
- `1` Ethernet MAC configured for RMII PHY: Ethernet MAC PHY interface=RMII

### SPI3_REMAP

AFIO_MAPR offset 0x04, bits 28 (1 bit)

Scope: connectivity line devices (RM0008 Table 57)

- `0` no remap: PA15=SPI3_NSS/I2S3_WS, PB3=SPI3_SCK/I2S3_CK, PB4=SPI3_MISO, PB5=SPI3_MOSI/I2S3_SD
- `1` remap: PA4=SPI3_NSS/I2S3_WS, PC10=SPI3_SCK/I2S3_CK, PC11=SPI3_MISO, PC12=SPI3_MOSI/I2S3_SD

### TIM2ITR1_IREMAP

AFIO_MAPR offset 0x04, bits 29 (1 bit)

Scope: connectivity line devices

- `0` Ethernet PTP output connected to TIM2_ITR1: TIM2_ITR1=Ethernet PTP output
- `1` USB OTG SOF output connected to TIM2_ITR1: TIM2_ITR1=USB OTG SOF output

### PTP_PPS_REMAP

AFIO_MAPR offset 0x04, bits 30 (1 bit)

Scope: connectivity line devices

- `0` PTP_PPS not output on PB5
- `1` PTP_PPS output on PB5: PTP_PPS=PB5

### TIM9_REMAP

AFIO_MAPR2 offset 0x1C, bits 5 (1 bit)

Scope: AFIO_MAPR2 devices (RM0008 Section 9.4.7; see Tables 47-51)

- `0` no remap: PA2=TIM9_CH1, PA3=TIM9_CH2
- `1` remap: PE5=TIM9_CH1, PE6=TIM9_CH2

### TIM10_REMAP

AFIO_MAPR2 offset 0x1C, bits 6 (1 bit)

Scope: AFIO_MAPR2 devices (RM0008 Section 9.4.7; see Tables 47-51)

- `0` no remap: PB8=TIM10_CH1
- `1` remap: PF6=TIM10_CH1

### TIM11_REMAP

AFIO_MAPR2 offset 0x1C, bits 7 (1 bit)

Scope: AFIO_MAPR2 devices (RM0008 Section 9.4.7; see Tables 47-51)

- `0` no remap: PB9=TIM11_CH1
- `1` remap: PF7=TIM11_CH1

### TIM13_REMAP

AFIO_MAPR2 offset 0x1C, bits 8 (1 bit)

Scope: AFIO_MAPR2 devices (RM0008 Section 9.4.7; see Tables 47-51)

- `0` no remap: PA6=TIM13_CH1
- `1` remap: PF8=TIM13_CH1

### TIM14_REMAP

AFIO_MAPR2 offset 0x1C, bits 9 (1 bit)

Scope: AFIO_MAPR2 devices (RM0008 Section 9.4.7; see Tables 47-51)

- `0` no remap: PA7=TIM14_CH1
- `1` remap: PF9=TIM14_CH1

### FSMC_NADV

AFIO_MAPR2 offset 0x1C, bits 10 (1 bit)

Scope: AFIO_MAPR2 devices

- `0` NADV connected to output (default): FSMC_NADV=connected to output
- `1` NADV not connected (pin free for another peripheral): FSMC_NADV=not connected
