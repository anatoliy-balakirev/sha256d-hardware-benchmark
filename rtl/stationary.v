`define QUIET_FINAL
// Fixed workload for architecture comparison. Each transaction is SHA256(SHA256(80 bytes)).
// No search logic or network interface. Input/output byte order is big endian.
// One enabled clock per round, plus one add-back clock per 512-bit block.
// This stationary variant requires 16 slots. Leave BANKS at 16.
module sha80 #(parameter integer BANKS=16)(
    input wire clk, input wire rst, input wire en,
    input wire [31:0] din, output wire take,
    output reg valid, output reg [255:0] digest
);
    localparam [255:0] IV = 256'h6a09e667bb67ae853c6ef372a54ff53a510e527f9b05688c1f83d9ab5be0cd19;
    reg [6:0] t;
    reg [1:0] phase;
    reg [31:0] a,b,c,d,e,f,g,h;
    wire [31:0] w [0:15];
    reg [31:0] bw [0:15];
    genvar ix;
    generate for(ix=0;ix<16;ix=ix+1) begin: phase_row
        assign w[ix]=((ix/BANKS)%2==0) ? bw[ix] : ~bw[ix];
    end endgenerate

    function [31:0] k;
        input [5:0] idx;
        begin
            case (idx)
                6'd0: k = 32'h428a2f98;
                6'd1: k = 32'h71374491;
                6'd2: k = 32'hb5c0fbcf;
                6'd3: k = 32'he9b5dba5;
                6'd4: k = 32'h3956c25b;
                6'd5: k = 32'h59f111f1;
                6'd6: k = 32'h923f82a4;
                6'd7: k = 32'hab1c5ed5;
                6'd8: k = 32'hd807aa98;
                6'd9: k = 32'h12835b01;
                6'd10: k = 32'h243185be;
                6'd11: k = 32'h550c7dc3;
                6'd12: k = 32'h72be5d74;
                6'd13: k = 32'h80deb1fe;
                6'd14: k = 32'h9bdc06a7;
                6'd15: k = 32'hc19bf174;
                6'd16: k = 32'he49b69c1;
                6'd17: k = 32'hefbe4786;
                6'd18: k = 32'h0fc19dc6;
                6'd19: k = 32'h240ca1cc;
                6'd20: k = 32'h2de92c6f;
                6'd21: k = 32'h4a7484aa;
                6'd22: k = 32'h5cb0a9dc;
                6'd23: k = 32'h76f988da;
                6'd24: k = 32'h983e5152;
                6'd25: k = 32'ha831c66d;
                6'd26: k = 32'hb00327c8;
                6'd27: k = 32'hbf597fc7;
                6'd28: k = 32'hc6e00bf3;
                6'd29: k = 32'hd5a79147;
                6'd30: k = 32'h06ca6351;
                6'd31: k = 32'h14292967;
                6'd32: k = 32'h27b70a85;
                6'd33: k = 32'h2e1b2138;
                6'd34: k = 32'h4d2c6dfc;
                6'd35: k = 32'h53380d13;
                6'd36: k = 32'h650a7354;
                6'd37: k = 32'h766a0abb;
                6'd38: k = 32'h81c2c92e;
                6'd39: k = 32'h92722c85;
                6'd40: k = 32'ha2bfe8a1;
                6'd41: k = 32'ha81a664b;
                6'd42: k = 32'hc24b8b70;
                6'd43: k = 32'hc76c51a3;
                6'd44: k = 32'hd192e819;
                6'd45: k = 32'hd6990624;
                6'd46: k = 32'hf40e3585;
                6'd47: k = 32'h106aa070;
                6'd48: k = 32'h19a4c116;
                6'd49: k = 32'h1e376c08;
                6'd50: k = 32'h2748774c;
                6'd51: k = 32'h34b0bcb5;
                6'd52: k = 32'h391c0cb3;
                6'd53: k = 32'h4ed8aa4a;
                6'd54: k = 32'h5b9cca4f;
                6'd55: k = 32'h682e6ff3;
                6'd56: k = 32'h748f82ee;
                6'd57: k = 32'h78a5636f;
                6'd58: k = 32'h84c87814;
                6'd59: k = 32'h8cc70208;
                6'd60: k = 32'h90befffa;
                6'd61: k = 32'ha4506ceb;
                6'd62: k = 32'hbef9a3f7;
                6'd63: k = 32'hc67178f2;
                default: k = 0;
            endcase
        end
    endfunction
    function [31:0] rr;
        input [31:0] x;
        input integer n;
        begin rr=(x>>n) | (x<<(32-n)); end
    endfunction

    // Slots are arranged by age, then bank. At round t, select the word
    // from t-D using age floor((D-1)/BANKS) and bank (t-D) modulo BANKS.
    localparam [3:0] MASK=BANKS-1;
    wire [3:0] slot=t[3:0] & MASK;
    // Registered one-hot bank select. One physical bank advances per enabled round.
    reg [BANKS-1:0] wheel;
    always @(posedge clk)
        if (rst || (en && t==64)) wheel<=1;
        else if (en) wheel<=(wheel<<1) | (wheel>>(BANKS-1));
    reg awake;
    always @(posedge clk)
        if (rst) awake<=0;
        else if (en) awake<=t>=14 && t<62;
    wire [BANKS-1:0] opening=awake ? wheel : 0;
    wire [31:0] m16_tree[0:BANKS];
    assign m16_tree[0]=0;
    genvar sel16;
    generate for (sel16=0;sel16<BANKS;sel16=sel16+1) begin: read16
        assign m16_tree[sel16+1]=m16_tree[sel16] |
            (opening[(sel16+15)%BANKS] ? w[(14/BANKS)*BANKS+sel16] : 32'b0);
    end endgenerate
    wire [31:0] m16=m16_tree[BANKS];
    wire [31:0] m15_tree[0:BANKS];
    assign m15_tree[0]=0;
    genvar sel15;
    generate for (sel15=0;sel15<BANKS;sel15=sel15+1) begin: read15
        assign m15_tree[sel15+1]=m15_tree[sel15] |
            (opening[(sel15+14)%BANKS] ? w[(13/BANKS)*BANKS+sel15] : 32'b0);
    end endgenerate
    wire [31:0] m15=m15_tree[BANKS];
    wire [31:0] m7_tree[0:BANKS];
    assign m7_tree[0]=0;
    genvar sel7;
    generate for (sel7=0;sel7<BANKS;sel7=sel7+1) begin: read7
        assign m7_tree[sel7+1]=m7_tree[sel7] |
            (opening[(sel7+6)%BANKS] ? w[(5/BANKS)*BANKS+sel7] : 32'b0);
    end endgenerate
    wire [31:0] m7=m7_tree[BANKS];
    wire [31:0] m2_tree[0:BANKS];
    assign m2_tree[0]=0;
    genvar sel2;
    generate for (sel2=0;sel2<BANKS;sel2=sel2+1) begin: read2
        assign m2_tree[sel2+1]=m2_tree[sel2] |
            (opening[(sel2+1)%BANKS] ? w[(0/BANKS)*BANKS+sel2] : 32'b0);
    end endgenerate
    wire [31:0] m2=m2_tree[BANKS];
`ifdef ISOLATE_EXPAND
    wire [31:0] use_expansion={32{t>=16 && t<64}};
    wire [31:0] p15=m15&use_expansion, p2=m2&use_expansion;
    wire [31:0] s0 = rr(p15,7) ^ rr(p15,18) ^ (p15 >> 3);
    wire [31:0] s1 = rr(p2,17) ^ rr(p2,19) ^ (p2 >> 10);
    wire [31:0] expanded = (m16&use_expansion) + s0 + (m7&use_expansion) + s1;
`else
    wire [31:0] s0 = rr(m15,7) ^ rr(m15,18) ^ (m15 >> 3);
    wire [31:0] s1 = rr(m2,17) ^ rr(m2,19) ^ (m2 >> 10);
    wire [31:0] acc0_sum,acc0_carry,acc0_co;
    `ifdef STRUCTURAL
    wire [31:0] acc0_sn,acc0_cn;
    FAx1_ASAP7_75t_SRAM acc0_cells[31:0](.A(~(m16)),.B(~(m7)),.CI(~(s0)),.SN(acc0_sn),.CON(acc0_cn));
    assign acc0_sum=acc0_sn; assign acc0_co=acc0_cn;
    `else
    assign acc0_sum=(m16)^(m7)^(s0);
    assign acc0_co=((m16)&(m7))|(((m16)^(m7))&(s0));
    `endif
    assign acc0_carry={acc0_co[30:0],1'b0};
    wire [31:0] acc1_sum,acc1_carry,acc1_co;
    `ifdef STRUCTURAL
    wire [31:0] acc1_sn,acc1_cn;
    FAx1_ASAP7_75t_SRAM acc1_cells[31:0](.A((acc0_sum)),.B((acc0_carry)),.CI((s1)),.SN(acc1_sn),.CON(acc1_cn));
    assign acc1_sum=~acc1_sn; assign acc1_co=~acc1_cn;
    `else
    assign acc1_sum=(acc0_sum)^(acc0_carry)^(s1);
    assign acc1_co=((acc0_sum)&(acc0_carry))|(((acc0_sum)^(acc0_carry))&(s1));
    `endif
    assign acc1_carry={acc1_co[30:0],1'b0};
    wire [31:0] expanded = acc1_sum+acc1_carry;
`endif
    assign take = en && !rst && ((phase==0 && t<16) || (phase==1 && t<4));
    // First pass, 640 message bits. Second pass, 256 message bits.
    wire [31:0] head = (phase==0) ? din :
                       (phase==1) ? ((t<4) ? din : (t==4) ? 32'h80000000 :
                                     (t==15) ? 32'd640 : 0) :
                       (t<8) ? digest[255-t[2:0]*32 -: 32] :
                       (t==8) ? 32'h80000000 : (t==15) ? 32'd256 : 0;
    reg [31:0] staged;
    always @(posedge clk)
        if(en && !rst && t>=15 && t<63) staged<=expanded;
    wire [31:0] next_word = (t<16) ? head : staged;
    genvar i;
    generate for(i=0;i<16;i=i+1) begin: words
        if(i<BANKS) begin: newest
            always @* if(!clk && en && !rst && t<62 && wheel[i%BANKS]) bw[i]=next_word;
        end else begin: older
            always @(posedge clk)
                if(en && !rst && t<64 && wheel[i%BANKS]) bw[i]<=~bw[i-BANKS];
        end
    end endgenerate

    wire [255:0] start = phase==1 ? digest : IV;
    wire [31:0] x0,x1,x2,x3,x4,x5,x6,x7;
    reg priming;
    always @(posedge clk) if (rst) priming<=1; else if (en) priming<=t==64;
    assign {x0,x1,x2,x3,x4,x5,x6,x7} = priming ? start : {a,b,c,d,e,f,g,h};
    wire [31:0] big0 = rr(x0,2)^rr(x0,13)^rr(x0,22);
    wire [31:0] big1 = rr(x4,6)^rr(x4,11)^rr(x4,25);
    wire [31:0] choose = (x4 & x5) ^ (~x4 & x6);
    wire [31:0] majority = (x0 & x1) ^ (x0 & x2) ^ (x1 & x2);
    wire [31:0] compress0_sum,compress0_carry,compress0_co;
    `ifdef STRUCTURAL
    wire [31:0] compress0_sn,compress0_cn;
    FAx1_ASAP7_75t_SRAM compress0_cells[31:0](.A(~(x7)),.B(~(big1)),.CI(~(choose)),.SN(compress0_sn),.CON(compress0_cn));
    assign compress0_sum=compress0_sn; assign compress0_co=compress0_cn;
    `else
    assign compress0_sum=(x7)^(big1)^(choose);
    assign compress0_co=((x7)&(big1))|(((x7)^(big1))&(choose));
    `endif
    assign compress0_carry={compress0_co[30:0],1'b0};
    wire [31:0] compress1_sum,compress1_carry,compress1_co;
    `ifdef STRUCTURAL
    wire [31:0] compress1_sn,compress1_cn;
    FAx1_ASAP7_75t_SRAM compress1_cells[31:0](.A((compress0_sum)),.B((compress0_carry)),.CI((k(t[5:0]))),.SN(compress1_sn),.CON(compress1_cn));
    assign compress1_sum=~compress1_sn; assign compress1_co=~compress1_cn;
    `else
    assign compress1_sum=(compress0_sum)^(compress0_carry)^(k(t[5:0]));
    assign compress1_co=((compress0_sum)&(compress0_carry))|(((compress0_sum)^(compress0_carry))&(k(t[5:0])));
    `endif
    assign compress1_carry={compress1_co[30:0],1'b0};
    wire [31:0] compress2_sum,compress2_carry,compress2_co;
    `ifdef STRUCTURAL
    wire [31:0] compress2_sn,compress2_cn;
    FAx1_ASAP7_75t_SRAM compress2_cells[31:0](.A(~(compress1_sum)),.B(~(compress1_carry)),.CI(~(next_word)),.SN(compress2_sn),.CON(compress2_cn));
    assign compress2_sum=compress2_sn; assign compress2_co=compress2_cn;
    `else
    assign compress2_sum=(compress1_sum)^(compress1_carry)^(next_word);
    assign compress2_co=((compress1_sum)&(compress1_carry))|(((compress1_sum)^(compress1_carry))&(next_word));
    `endif
    assign compress2_carry={compress2_co[30:0],1'b0};
    reg [31:0] middle0; always @* if (!clk) middle0=compress2_sum;
    reg [31:0] middle1; always @* if (!clk) middle1=compress2_carry;
    wire [31:0] u = middle0 + middle1;
    wire [31:0] v = big0 + majority;
`ifdef SHARE_FINAL
    // The last four values entering A reach D, C, B, A in that order.
    // E similarly supplies H, G, F, E. Retire two words per clock as they
    // become available. Each old chaining word is read before it is replaced.
    wire closing=t>=61 && t<=64;
    wire [1:0] stage=closing ? (t[1:0]-2'd1) : 2'd0;
    wire [31:0] feed_a = (closing ? a : 32'b0) + start[128+32*stage +: 32];
    wire [31:0] feed_e = (closing ? e : 32'b0) + start[32*stage +: 32];
    genvar pair;
    generate for(pair=0;pair<4;pair=pair+1) begin: retire
        always @(posedge clk) if(!rst && en && t==61+pair) begin
            digest[128+32*pair +: 32]<=feed_a;
            digest[32*pair +: 32]<=feed_e;
        end
    end endgenerate
`endif
`ifdef QUIET_FINAL
    reg finishing;
    always @(posedge clk)
        if(rst) finishing<=0;
        else if(en) finishing<=t==63;
    wire [255:0] quiet_input = finishing ? {a,b,c,d,e,f,g,h} : 256'b0;
    genvar lane;
    generate for(lane=0;lane<8;lane=lane+1) begin: quiet
        always @(posedge clk) if(!rst && en && t==64)
            digest[32*lane +: 32]<=quiet_input[32*lane +: 32]+start[32*lane +: 32];
    end endgenerate
`endif
    always @(posedge clk) begin
        if(rst) begin
            t<=0; phase<=0; valid<=0;
        end else begin
            valid<=0;
            if(en) begin
                if(t<64) begin
                    a<=u+v; b<=x0; c<=x1; d<=x2;
                    e<=x3+u; f<=x4; g<=x5; h<=x6;
                    t<=t+1'b1;
                end else begin
`ifndef SHARE_FINAL
`ifndef QUIET_FINAL
                    digest<={a+start[255:224],b+start[223:192],c+start[191:160],d+start[159:128],
                             e+start[127:96],f+start[95:64],g+start[63:32],h+start[31:0]};
`endif
`endif
                    t<=0;
                    phase<=phase==2 ? 0 : phase+1'b1;
                    valid<=phase==2;
                end
            end
        end
    end
endmodule

