# NUCLEO-F401RE

- Vendor: STMicroelectronics
- Kind: nucleo (batch 2)
- MCU: STM32F401R(D-E)Tx (LQFP64)
- Flash/RAM: 393216 B / 98304 B
- Physical: unknown

| Position | Pin | Silkscreen | Arduino | Power | AF |
|---|---|---|---|---|---|
| 1 |  |  |  |  |  |
| 2 | IOREF | IOREF |  |  |  |
| 3 | RESET | RESET NRST |  |  |  |
| 4 | +3.3V | +3.3V |  | yes |  |
| 5 | +5V | +5V |  | yes |  |
| 6 | GND | GND |  | yes |  |
| 7 | GND | GND |  | yes |  |
| 8 | VIN | VIN |  | yes |  |
| 1 | A0 | A0 mcu:PA0 |  |  | TIM2:CH1:1;TIM2:ETR:1;TIM5:CH1:2;USART2:CTS:7 |
| 2 | A1 | A1 mcu:PA1 |  |  | TIM2:CH2:1;TIM5:CH2:2;USART2:RTS:7 |
| 3 | A2 | A2 mcu:PA4 |  |  | SPI1:NSS:5;SPI3:I2S3_WS:6;SPI3:NSS:6;USART2:CK:7 |
| 4 | A3 | A3 mcu:PB0 |  |  | TIM1:CH2N:1;TIM3:CH3:2 |
| 5 | A4 | A4 PC1 PB9 |  |  |  |
| 6 | A5 | A5 PC0 PB8 |  |  |  |
| 1 | D8 | D8 mcu:PA9 |  |  | I2C3:SMBA:4;TIM1:CH2:1;USART1:TX:7 |
| 2 | D9 | D9 mcu:PC7 |  |  | SDIO:D7:12;SPI3:I2S3_MCK:6;TIM3:CH2:2;USART6:RX:8 |
| 3 | D10 | D10 mcu:PB6 |  |  | I2C1:SCL:4;TIM4:CH1:2;USART1:TX:7 |
| 4 | D11 | D11 mcu:PA7 |  |  | SPI1:MOSI:5;TIM1:CH1N:1;TIM3:CH2:2 |
| 5 | D12 | D12 mcu:PA6 |  |  | SPI1:MISO:5;TIM1:BKIN:1;TIM3:CH1:2 |
| 6 | D13 | D13 mcu:PA5 |  |  | SPI1:SCK:5;TIM2:CH1:1;TIM2:ETR:1 |
| 7 | GND | GND |  | yes |  |
| 8 | AREF | AREF AVDD |  | yes |  |
| 9 | D14 | D14 mcu:PB9 |  |  | I2C1:SDA:4;SDIO:D5:12;SPI2:I2S2_WS:5;SPI2:NSS:5;TIM11:CH1:3;TIM4:CH4:2 |
| 10 | D15 | D15 mcu:PB8 |  |  | I2C1:SCL:4;SDIO:D4:12;TIM10:CH1:3;TIM4:CH3:2 |
| 1 | D0 | D0 mcu:PA3 |  |  | TIM2:CH4:1;TIM5:CH4:2;TIM9:CH2:3;USART2:RX:7 |
| 2 | D1 | D1 mcu:PA2 |  |  | TIM2:CH3:1;TIM5:CH3:2;TIM9:CH1:3;USART2:TX:7 |
| 3 | D2 | D2 mcu:PA10 |  |  | OTG_FS:USB_OTG_FS_ID:10;TIM1:CH3:1;USART1:RX:7 |
| 4 | D3 | D3 mcu:PB3 |  |  | I2C2:SDA:9;SPI1:SCK:5;SPI3:I2S3_CK:6;SPI3:SCK:6;TIM2:CH2:1;TRACE:SYS_JTDO-SWO:0 |
| 5 | D4 | D4 mcu:PB5 |  |  | I2C1:SMBA:4;SPI1:MOSI:5;SPI3:I2S3_SD:6;SPI3:MOSI:6;TIM3:CH2:2 |
| 6 | D5 | D5 mcu:PB4 |  |  | I2C3:SDA:9;I2S3ext:I2S3_ext_SD:7;SPI1:MISO:5;SPI3:MISO:6;TIM3:CH1:2;TRACE:SYS_JTRST:0 |
| 7 | D6 | D6 mcu:PB10 |  |  | I2C2:SCL:4;SPI2:I2S2_CK:5;SPI2:SCK:5;TIM2:CH3:1 |
| 8 | D7 | D7 mcu:PA8 |  |  | I2C3:SCL:4;MCO:RCC_MCO_1:0;OTG_FS:USB_OTG_FS_SOF:10;TIM1:CH1:1;USART1:CK:7 |
| 1 | PC10 | PC10 |  |  | SDIO:D2:12;SPI3:I2S3_CK:6;SPI3:SCK:6 |
| 2 | PC11 | PC11 |  |  | I2S3ext:I2S3_ext_SD:5;SDIO:D3:12;SPI3:MISO:6 |
| 3 | PC12 | PC12 |  |  | SDIO:CK:12;SPI3:I2S3_SD:6;SPI3:MOSI:6 |
| 4 | PD2 | PD2 |  |  | SDIO:CMD:12;TIM3:ETR:2 |
| 5 | VDD | VDD |  | yes |  |
| 6 | E5V | E5V |  | yes |  |
| 7 | BOOT0 | BOOT0 |  |  |  |
| 8 | GND | GND |  | yes |  |
| 9 |  |  |  |  |  |
| 10 |  |  |  |  |  |
| 11 |  |  |  |  |  |
| 12 | IOREF | IOREF |  |  |  |
| 13 | PA13 | PA13 |  |  | TRACE:SYS_JTMS-SWDIO:0 |
| 14 | RESET | RESET |  |  |  |
| 15 | PA14 | PA14 |  |  | TRACE:SYS_JTCK-SWCLK:0 |
| 16 | +3.3V | +3.3V |  | yes |  |
| 17 | PA15 | PA15 |  |  | SPI1:NSS:5;SPI3:I2S3_WS:6;SPI3:NSS:6;TIM2:CH1:1;TIM2:ETR:1;TRACE:SYS_JTDI:0 |
| 18 | +5V | +5V |  | yes |  |
| 19 | GND | GND |  | yes |  |
| 20 | GND | GND |  | yes |  |
| 21 | PB7 | PB7 |  |  | I2C1:SDA:4;TIM4:CH2:2;USART1:RX:7 |
| 22 | GND | GND |  | yes |  |
| 23 | PC13 | PC13 |  |  |  |
| 24 | VIN | VIN |  | yes |  |
| 25 | PC14 | PC14 |  |  |  |
| 26 |  |  |  |  |  |
| 27 | PC15 | PC15 |  |  |  |
| 28 | PA0 | PA0 |  |  | TIM2:CH1:1;TIM2:ETR:1;TIM5:CH1:2;USART2:CTS:7 |
| 29 | PH0 | PH0 |  |  |  |
| 30 | PA1 | PA1 |  |  | TIM2:CH2:1;TIM5:CH2:2;USART2:RTS:7 |
| 31 | PH1 | PH1 |  |  |  |
| 32 | PA4 | PA4 |  |  | SPI1:NSS:5;SPI3:I2S3_WS:6;SPI3:NSS:6;USART2:CK:7 |
| 33 | VBAT | VBAT |  | yes |  |
| 34 | PB0 | PB0 |  |  | TIM1:CH2N:1;TIM3:CH3:2 |
| 35 | PC2 | PC2 |  |  | I2S2ext:I2S2_ext_SD:6;SPI2:MISO:5 |
| 36 | PC1 or PB9 | PC1 or PB9 PC1 PB9 |  |  |  |
| 37 | PC3 | PC3 |  |  | SPI2:I2S2_SD:5;SPI2:MOSI:5 |
| 38 | PC0 or PB8 | PC0 or PB8 PC0 PB8 |  |  |  |
| 1 | PC9 | PC9 |  |  | I2C3:SDA:4;MCO:RCC_MCO_2:0;SDIO:D1:12;SPI1:I2S_CKIN:5;TIM3:CH4:2 |
| 2 | PC8 | PC8 |  |  | SDIO:D0:12;TIM3:CH3:2;USART6:CK:8 |
| 3 | PB8 | PB8 |  |  | I2C1:SCL:4;SDIO:D4:12;TIM10:CH1:3;TIM4:CH3:2 |
| 4 | PC6 | PC6 |  |  | SDIO:D6:12;SPI2:I2S2_MCK:5;TIM3:CH1:2;USART6:TX:8 |
| 5 | PB9 | PB9 |  |  | I2C1:SDA:4;SDIO:D5:12;SPI2:I2S2_WS:5;SPI2:NSS:5;TIM11:CH1:3;TIM4:CH4:2 |
| 6 | PC5 | PC5 |  |  |  |
| 7 | AVDD | AVDD |  | yes |  |
| 8 | U5V | U5V |  | yes |  |
| 9 |  |  |  |  |  |
| 10 |  |  |  |  |  |
| 11 | PA5 | PA5 |  |  | SPI1:SCK:5;TIM2:CH1:1;TIM2:ETR:1 |
| 12 | PA12 | PA12 |  |  | OTG_FS:USB_OTG_FS_DP:10;TIM1:ETR:1;USART1:RTS:7;USART6:RX:8 |
| 13 | PA6 | PA6 |  |  | SPI1:MISO:5;TIM1:BKIN:1;TIM3:CH1:2 |
| 14 | PA11 | PA11 |  |  | OTG_FS:USB_OTG_FS_DM:10;TIM1:CH4:1;USART1:CTS:7;USART6:TX:8 |
| 15 | PA7 | PA7 |  |  | SPI1:MOSI:5;TIM1:CH1N:1;TIM3:CH2:2 |
| 16 | PB12 | PB12 |  |  | I2C2:SMBA:4;SPI2:I2S2_WS:5;SPI2:NSS:5;TIM1:BKIN:1 |
| 17 | PB6 | PB6 |  |  | I2C1:SCL:4;TIM4:CH1:2;USART1:TX:7 |
| 18 |  |  |  |  |  |
| 19 | PC7 | PC7 |  |  | SDIO:D7:12;SPI3:I2S3_MCK:6;TIM3:CH2:2;USART6:RX:8 |
| 20 | GND | GND |  | yes |  |
| 21 | PA9 | PA9 |  |  | I2C3:SMBA:4;TIM1:CH2:1;USART1:TX:7 |
| 22 | PB2 | PB2 |  |  |  |
| 23 | PA8 | PA8 |  |  | I2C3:SCL:4;MCO:RCC_MCO_1:0;OTG_FS:USB_OTG_FS_SOF:10;TIM1:CH1:1;USART1:CK:7 |
| 24 | PB1 | PB1 |  |  | TIM1:CH3N:1;TIM3:CH4:2 |
| 25 | PB10 | PB10 |  |  | I2C2:SCL:4;SPI2:I2S2_CK:5;SPI2:SCK:5;TIM2:CH3:1 |
| 26 | PB15 | PB15 |  |  | RTC_50Hz:RTC_REFIN:0;SPI2:I2S2_SD:5;SPI2:MOSI:5;TIM1:CH3N:1 |
| 27 | PB4 | PB4 |  |  | I2C3:SDA:9;I2S3ext:I2S3_ext_SD:7;SPI1:MISO:5;SPI3:MISO:6;TIM3:CH1:2;TRACE:SYS_JTRST:0 |
| 28 | PB14 | PB14 |  |  | I2S2ext:I2S2_ext_SD:6;SPI2:MISO:5;TIM1:CH2N:1 |
| 29 | PB5 | PB5 |  |  | I2C1:SMBA:4;SPI1:MOSI:5;SPI3:I2S3_SD:6;SPI3:MOSI:6;TIM3:CH2:2 |
| 30 | PB13 | PB13 |  |  | SPI2:I2S2_CK:5;SPI2:SCK:5;TIM1:CH1N:1 |
| 31 | PB3 | PB3 |  |  | I2C2:SDA:9;SPI1:SCK:5;SPI3:I2S3_CK:6;SPI3:SCK:6;TIM2:CH2:1;TRACE:SYS_JTDO-SWO:0 |
| 32 | AGND | AGND |  | yes |  |
| 33 | PA10 | PA10 |  |  | OTG_FS:USB_OTG_FS_ID:10;TIM1:CH3:1;USART1:RX:7 |
| 34 | PC4 | PC4 |  |  |  |
| 35 | PA2 | PA2 |  |  | TIM2:CH3:1;TIM5:CH3:2;TIM9:CH1:3;USART2:TX:7 |
| 36 |  |  |  |  |  |
| 37 | PA3 | PA3 |  |  | TIM2:CH4:1;TIM5:CH4:2;TIM9:CH2:3;USART2:RX:7 |
| 38 |  |  |  |  |  |
