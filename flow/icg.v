// Logical model for the positive integrated clock gate in the reference library.
module CLKGATE_X1(input CK, input E, output GCK);
    reg latched_en;
    always @* if (!CK) latched_en <= E;
    assign GCK = CK & latched_en;
endmodule
