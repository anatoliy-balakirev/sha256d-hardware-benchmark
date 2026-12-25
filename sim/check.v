`timescale 1ps/1ps
`ifndef BANK_COUNT
`define BANK_COUNT 1
`endif
module tb;
    reg clk=0;
    always begin #18518 clk=1; #18519 clk=0; end
    reg rst=1, en=0;
    reg [31:0] din=0;
    wire take,valid;
    wire [255:0] digest;
`ifdef MAPPED
    sha80 dut(.clk(clk),.rst(rst),.en(en),.din(din),.take(take),.valid(valid),.digest(digest));
`else
    sha80 #(.BANKS(`BANK_COUNT)) dut(clk,rst,en,din,take,valid,digest);
`endif
    reg [895:0] tests[0:163];
    integer i, n, step, count, wc, pause, elapsed, cursor;
    integer transitions=0, j;
    reg [511:0] prev;
    reg [511:0] next;
    initial begin
        $readmemh("vectors.hex",tests);
        if (!$value$plusargs("N=%d",count)) count=163;
        if (!$value$plusargs("START=%d",cursor)) cursor=1;
        if (count<1 || cursor<1 || cursor+count>164) $fatal(1,"Invalid window");
        repeat(3) @(negedge clk);
        rst=0;
        elapsed=0;
        for(n=0;n<=count;n=n+1) begin
            i=(n==0 ? 0 : n-1+cursor);
            if(n==1 && $test$plusargs("trace")) begin
                $dumpfile("activity.vcd");
                $dumpvars(0,dut);
            end
            wc=0;
            step=0;
            while(step<195) begin
                pause=$test$plusargs("stall") && (elapsed%17==6 || elapsed%17==7);
                en=!pause;
                if (wc<20) din=tests[i][895-32*wc -: 32];
                else din=0;
                #1000;
                if(take !== (en && (step<16 || (step>=65 && step<69)))) $fatal(1,"input handshake %d:%d",i,step);
                if(take) wc=wc+1;
                if(en) step=step+1;
                @(negedge clk);
                elapsed=elapsed+1;
                if(valid !== (step==195)) $fatal(1,"valid timing %d:%d",i,step);
`ifndef MAPPED
                for(j=0;j<16;j=j+1) next[32*j +:32]=dut.w[j];
                if(n>0) transitions=transitions+$countones(prev^next);
                prev=next;
`endif
            end
            if(wc!=20 || digest!==tests[i][255:0]) begin
                $display("expected %h, received %h",tests[i][255:0],digest);
                $fatal(1,"digest %d mismatch with %d words",i,wc);
            end
        end
`ifdef MAPPED
        $display("PASS gate checked=%0d timed=%0d cycles_per_digest=195",count+1,count);
`else
        $display("PASS checked=%0d timed=%0d cycles_per_digest=195 schedule_bit_flips=%0d",count+1,count,transitions);
`endif
        $finish;
    end
endmodule

