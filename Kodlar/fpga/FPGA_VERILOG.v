module yangin_tespit (
    input  wire clk,           // 100MHz
    input  wire uart_rx,       // B18 (Python'dan gelen komut)
    output wire uart_tx,       // A18 (Python'a giden veri - YENİ PİN!)
    input  wire duman_sensor,  // JA1
    input  wire isi_sensor,    // JA2
    input  wire sw0, sw1, sw2, // Debug
    input  wire sw13, sw14, sw15, // Mod Seçiciler
    output wire [7:0] seg,     
    output wire [3:0] an,      
    output wire [2:0] led_mod, 
    output wire buzzer_out,    
    output wire role_out       
);

    parameter BAUD_LIMIT = 10417; // 9600 Baud için (100MHz / 9600)

    // --- 1. UART ALICI (RX) - Python'dan Yangın Komutu Alma ---
    reg [1:0] rx_sync; 
    always @(posedge clk) rx_sync <= {rx_sync[0], uart_rx};
    wire rx_stable = rx_sync[1];

    reg [13:0] rx_count = 0; reg [3:0] rx_bit = 0; reg [7:0] rx_byte = 0;
    reg [1:0] rx_state = 0;  reg rx_ready = 0;

    always @(posedge clk) begin
        rx_ready <= 0;
        case (rx_state)
            0: begin rx_count <= 0; rx_bit <= 0; if (rx_stable == 0) rx_state <= 1; end
            1: begin
                if (rx_count == BAUD_LIMIT / 2) begin
                    if (rx_stable == 0) begin rx_count <= 0; rx_state <= 2; end 
                    else rx_state <= 0;
                end else rx_count <= rx_count + 1;
            end
            2: begin
                if (rx_count == BAUD_LIMIT) begin
                    rx_count <= 0; rx_byte[rx_bit] <= rx_stable;
                    if (rx_bit == 7) rx_state <= 3; else rx_bit <= rx_bit + 1;
                end else rx_count <= rx_count + 1;
            end
            3: begin
                if (rx_count == BAUD_LIMIT) begin
                    if (rx_stable == 1) rx_ready <= 1; 
                    rx_state <= 0;
                end else rx_count <= rx_count + 1;
            end
        endcase
    end

    // Kamera Zamanlayıcısı (5 Saniye)
    reg [31:0] p_count = 0;
    always @(posedge clk) begin
        if (rx_ready && rx_byte == 8'h31) p_count <= 500_000_000;
        else if (p_count > 0) p_count <= p_count - 1;
    end

    // --- 2. MANTIK VE SENSÖRLER ---
    wire k = (p_count > 0) || sw2;          
    wire d = (duman_sensor == 1'b0) || sw1; 
    wire i = (isi_sensor == 1'b0) || sw0;   
    wire [2:0] conf = {sw15, sw14, sw13}; 
    
    reg alarm_aktif;
    always @(*) begin
        case(conf)
            3'b000: alarm_aktif = (k || d || i);
            3'b100: alarm_aktif = k && (d || i);
            3'b010: alarm_aktif = d && (k || i);
            3'b001: alarm_aktif = i && (k || d);
            3'b110: alarm_aktif = (k && d);
            3'b101: alarm_aktif = (k && i);
            3'b011: alarm_aktif = (d && i);
            3'b111: alarm_aktif = (k && d && i);
            default: alarm_aktif = (k || d || i);
        endcase
    end
    assign led_mod = conf;
    assign role_out = !alarm_aktif;

    // --- 3. UART VERICI (TX) - Python'a Durum Bildirme (YENİ) ---
    // Gönderilecek Paket: "T:24,D:X,I:X,R:X,M:XXX\n" (22 Karakter)
    wire [7:0] tx_data [0:22];
    assign tx_data[0] = 8'h54;  // 'T'
    assign tx_data[1] = 8'h3A;  // ':'
    assign tx_data[2] = 8'h32;  // '2' (Sıcaklık onlar basamağı)
    assign tx_data[3] = 8'h34;  // '4' (Sıcaklık birler basamağı)
    assign tx_data[4] = 8'h2C;  // ','
    assign tx_data[5] = 8'h44;  // 'D'
    assign tx_data[6] = 8'h3A;  // ':'
    assign tx_data[7] = d ? 8'h31 : 8'h30; // '1' veya '0'
    assign tx_data[8] = 8'h2C;  // ','
    assign tx_data[9] = 8'h49;  // 'I'
    assign tx_data[10]= 8'h3A;  // ':'
    assign tx_data[11]= i ? 8'h31 : 8'h30;
    assign tx_data[12]= 8'h2C;  // ','
    assign tx_data[13]= 8'h52;  // 'R'
    assign tx_data[14]= 8'h3A;  // ':'
    assign tx_data[15]= alarm_aktif ? 8'h31 : 8'h30;
    assign tx_data[16]= 8'h2C;  // ','
    assign tx_data[17]= 8'h4D;  // 'M'
    assign tx_data[18]= 8'h3A;  // ':'
    assign tx_data[19]= sw15 ? 8'h31 : 8'h30;
    assign tx_data[20]= sw14 ? 8'h31 : 8'h30;
    assign tx_data[21]= sw13 ? 8'h31 : 8'h30;
    assign tx_data[22]= 8'h0A;  // '\n' (Yeni Satır - Python'un readline()'ı için şart)

    reg [31:0] tx_timer = 0;
    reg [4:0]  char_idx = 0;
    reg [13:0] tx_count = 0;
    reg [3:0]  tx_bit   = 0;
    reg [1:0]  tx_state = 0;
    reg tx_pin = 1;
    
    assign uart_tx = tx_pin;

    // Saniyede ~10 kere paket gönderimi
    always @(posedge clk) begin
        if (tx_state == 0) begin
            tx_pin <= 1;
            if (tx_timer >= 10_000_000) begin // 100ms Bekleme
                tx_timer <= 0;
                char_idx <= 0;
                tx_state <= 1;
            end else tx_timer <= tx_timer + 1;
        end
        else if (tx_state == 1) begin // Start Bit
            tx_pin <= 0;
            if (tx_count == BAUD_LIMIT) begin tx_count <= 0; tx_state <= 2; end 
            else tx_count <= tx_count + 1;
        end
        else if (tx_state == 2) begin // Veri Bitleri
            tx_pin <= tx_data[char_idx][tx_bit];
            if (tx_count == BAUD_LIMIT) begin
                tx_count <= 0;
                if (tx_bit == 7) begin tx_bit <= 0; tx_state <= 3; end 
                else tx_bit <= tx_bit + 1;
            end else tx_count <= tx_count + 1;
        end
        else if (tx_state == 3) begin // Stop Bit
            tx_pin <= 1;
            if (tx_count == BAUD_LIMIT) begin
                tx_count <= 0;
                if (char_idx == 22) tx_state <= 0; // Tüm paket bitti, bekleme moduna dön
                else begin char_idx <= char_idx + 1; tx_state <= 1; end // Sıradaki karaktere geç
            end else tx_count <= tx_count + 1;
        end
    end

    // --- 4. DASHBOARD EKRANI ---
    reg [19:0] refresh_count = 0;
    always @(posedge clk) refresh_count <= refresh_count + 1;
    wire [1:0] active_digit = refresh_count[19:18]; 

    reg [7:0] seg_reg; reg [3:0] an_reg;
    always @(*) begin
        an_reg = 4'b1111; seg_reg = 8'b11111111;
        case(active_digit)
            2'b00: begin an_reg = 4'b0111; seg_reg = k ? {~sw15, 7'b1000110} : 8'b11111111; end
            2'b01: begin an_reg = 4'b1011; seg_reg = d ? {~sw14, 7'b0100001} : 8'b11111111; end
            2'b10: begin an_reg = 4'b1101; seg_reg = i ? {~sw13, 7'b0001001} : 8'b11111111; end
            2'b11: begin an_reg = 4'b1110; seg_reg = alarm_aktif ? 8'b10001000 : 8'b11111111; end
        endcase
    end
    assign seg = seg_reg; assign an = an_reg;

    reg [16:0] b_sayac = 0; reg b_sig = 0;
    always @(posedge clk) begin
        if (b_sayac >= 50_000) begin b_sayac <= 0; b_sig <= ~b_sig; end else b_sayac <= b_sayac + 1;
    end
    assign buzzer_out = (k || d || i) ? b_sig : 1'b0;

endmodule