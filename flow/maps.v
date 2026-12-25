(* techmap_celltype="$fa" *)
module _10_wc (A,B,C,X,Y);
parameter WIDTH=1;
input [WIDTH-1:0] A,B,C;
output [WIDTH-1:0] X,Y;
genvar j;
generate for (j=0;j<WIDTH;j=j+1) begin: lanes
   FA_X1 compressor(.A(A[j]),.B(B[j]),.CI(C[j]),.S(Y[j]),.CO(X[j]));
end endgenerate
endmodule

(* techmap_celltype="$alu" *)
module _10_wc_alu (A,B,CI,BI,X,Y,CO);
parameter A_SIGNED=0,B_SIGNED=0,A_WIDTH=1,B_WIDTH=1,Y_WIDTH=1;
input [A_WIDTH-1:0] A;
input [B_WIDTH-1:0] B;
input CI,BI;
output [Y_WIDTH-1:0] X,Y,CO;
wire _TECHMAP_FAIL_ = A_WIDTH!=32 || B_WIDTH!=32 || Y_WIDTH!=32;
wire [31:0] BB= BI ? ~B : B;
wire [31:0] CC={CO[30:0],CI};
assign X=A^BB;
genvar j;
generate for (j=0;j<32;j=j+1) begin: lanes
   FA_X1 sum(.A(A[j]),.B(BB[j]),.CI(CC[j]),.S(Y[j]),.CO(CO[j]));
end endgenerate
endmodule
