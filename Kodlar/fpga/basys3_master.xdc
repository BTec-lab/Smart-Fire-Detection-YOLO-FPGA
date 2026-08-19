## ------------------------------------------------------------------------
## Basys 3 FPGA Master XDC File
## Proje: Akıllı Yangın Tespit ve Söndürme Sistemi (V4 Dashboard)
## ------------------------------------------------------------------------

# --- Sistem Saati (Clock) ---
set_property PACKAGE_PIN W5 [get_ports clk]							
	set_property IOSTANDARD LVCMOS33 [get_ports clk]
	create_clock -add -name sys_clk_pin -period 10.00 -waveform {0 5} [get_ports clk]

# --- USB-UART Alıcı (RX) ---
set_property PACKAGE_PIN B18 [get_ports uart_rx]						
	set_property IOSTANDARD LVCMOS33 [get_ports uart_rx]

# --- Debug Switchleri (En Sağdaki 3 Switch) ---
# sw0: Kamera Simülasyonu
set_property PACKAGE_PIN V17 [get_ports {sw0}]					
	set_property IOSTANDARD LVCMOS33 [get_ports {sw0}]
# sw1: Duman Simülasyonu
set_property PACKAGE_PIN V16 [get_ports {sw1}]					
	set_property IOSTANDARD LVCMOS33 [get_ports {sw1}]
# sw2: Isı Simülasyonu
set_property PACKAGE_PIN W16 [get_ports {sw2}]					
	set_property IOSTANDARD LVCMOS33 [get_ports {sw2}]

# --- Mod Seçici Switchler (En Soldaki 3 Switch) ---
# sw13: Isı Zorunlu Modu
set_property PACKAGE_PIN U1 [get_ports {sw13}]					
	set_property IOSTANDARD LVCMOS33 [get_ports {sw13}]
# sw14: Duman Zorunlu Modu
set_property PACKAGE_PIN T1 [get_ports {sw14}]					
	set_property IOSTANDARD LVCMOS33 [get_ports {sw14}]
# sw15: Kamera Zorunlu Modu
set_property PACKAGE_PIN R2 [get_ports {sw15}]					
	set_property IOSTANDARD LVCMOS33 [get_ports {sw15}]

# --- Mod Geri Bildirim LED'leri ---
# led_mod[0] -> LED 13
set_property PACKAGE_PIN N3 [get_ports {led_mod[0]}]					
	set_property IOSTANDARD LVCMOS33 [get_ports {led_mod[0]}]
# led_mod[1] -> LED 14
set_property PACKAGE_PIN P1 [get_ports {led_mod[1]}]					
	set_property IOSTANDARD LVCMOS33 [get_ports {led_mod[1]}]
# led_mod[2] -> LED 15
set_property PACKAGE_PIN L1 [get_ports {led_mod[2]}]					
	set_property IOSTANDARD LVCMOS33 [get_ports {led_mod[2]}]

# --- 7 Segment Display (A-G ve Nokta) ---
set_property PACKAGE_PIN W7 [get_ports {seg[0]}]					
	set_property IOSTANDARD LVCMOS33 [get_ports {seg[0]}]
set_property PACKAGE_PIN W6 [get_ports {seg[1]}]					
	set_property IOSTANDARD LVCMOS33 [get_ports {seg[1]}]
set_property PACKAGE_PIN U8 [get_ports {seg[2]}]					
	set_property IOSTANDARD LVCMOS33 [get_ports {seg[2]}]
set_property PACKAGE_PIN V8 [get_ports {seg[3]}]					
	set_property IOSTANDARD LVCMOS33 [get_ports {seg[3]}]
set_property PACKAGE_PIN U5 [get_ports {seg[4]}]					
	set_property IOSTANDARD LVCMOS33 [get_ports {seg[4]}]
set_property PACKAGE_PIN V5 [get_ports {seg[5]}]					
	set_property IOSTANDARD LVCMOS33 [get_ports {seg[5]}]
set_property PACKAGE_PIN U7 [get_ports {seg[6]}]					
	set_property IOSTANDARD LVCMOS33 [get_ports {seg[6]}]
set_property PACKAGE_PIN V7 [get_ports {seg[7]}]					
	set_property IOSTANDARD LVCMOS33 [get_ports {seg[7]}]

# --- Display Digit Seçiciler (Anodes) ---
set_property PACKAGE_PIN U2 [get_ports {an[0]}]					
	set_property IOSTANDARD LVCMOS33 [get_ports {an[0]}]
set_property PACKAGE_PIN U4 [get_ports {an[1]}]					
	set_property IOSTANDARD LVCMOS33 [get_ports {an[1]}]
set_property PACKAGE_PIN V4 [get_ports {an[2]}]					
	set_property IOSTANDARD LVCMOS33 [get_ports {an[2]}]
set_property PACKAGE_PIN W4 [get_ports {an[3]}]					
	set_property IOSTANDARD LVCMOS33 [get_ports {an[3]}]

# --- Pmod JA Portu (Sensörler, Buzzer ve Röle) ---
# JA1: Duman Sensörü
set_property PACKAGE_PIN J1 [get_ports duman_sensor]				
	set_property IOSTANDARD LVCMOS33 [get_ports duman_sensor]
# JA2: Isı Sensörü
set_property PACKAGE_PIN L2 [get_ports isi_sensor]				
	set_property IOSTANDARD LVCMOS33 [get_ports isi_sensor]
# JA3: Buzzer Sinyal
set_property PACKAGE_PIN J2 [get_ports buzzer_out]				
	set_property IOSTANDARD LVCMOS33 [get_ports buzzer_out]
# JA4: Röle (Pompa)
set_property PACKAGE_PIN G2 [get_ports role_out]					
	set_property IOSTANDARD LVCMOS33 [get_ports role_out]
	set_property PULLUP true [get_ports role_out]

# --- Bitstream Ayarları ---
set_property BITSTREAM.GENERAL.COMPRESS TRUE [current_design]
set_property BITSTREAM.CONFIG.SPI_BUSWIDTH 4 [current_design]
set_property CONFIG_MODE SPIx4 [current_design]

# Python'a veri gönderen TX pini (A18)
set_property PACKAGE_PIN A18 [get_ports uart_tx]
set_property IOSTANDARD LVCMOS33 [get_ports uart_tx]