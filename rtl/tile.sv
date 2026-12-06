(* blackbox *) module cv(inout VDD,VSS,VTEST,input SRC,V5,V4,V3,V2,V1,V0
`ifdef AUTO_RECOVERY
    ,output RUN,UV_OK,READY
`endif
); endmodule
(* blackbox *) module cc(inout VDD,VSS,VTEST,VSENSE,input LOAD,I4,I3,I2,I1,I0
`ifdef AUTO_RECOVERY
    ,input LOAD_PERMIT
`endif
); endmodule
(* blackbox *) module adc(inout VDD,VSS,VTEST,VSENSE,input CH,TRACK,output CMP,
                          input A8,A7,A6,A5,A4,A3,A2,A1,A0); endmodule

module tt_um_gf180_powerlab #(parameter DBG_TX=0)(
    inout VPWR,VGND,input [7:0] ui_in, output [7:0] uo_out,
    input [7:0] uio_in,output [7:0] uio_out, uio_oe,input ena,clk,rst_n);
    wire vtest,vsense,cmp,en_v,en_i,track,ch,miso,oe,drdy,debug_tx;
    wire [5:0] v;
    wire [4:0] i;
    wire [8:0] a;
`ifdef AUTO_RECOVERY
    wire analog_run, uv_ok, load_ready;
`endif
    lab_control #(.DBG_TX(DBG_TX)) digital(
        clk,rst_n,ena,ui_in[3],ui_in[1],ui_in[0],ui_in[2],cmp,
        miso,oe,drdy,debug_tx,en_v,en_i,track,ch,v,i,a
`ifdef AUTO_RECOVERY
        ,uv_ok,load_ready
`endif
    );
`ifdef AUTO_RECOVERY
    cv source_i(VPWR,VGND,vtest,en_v,v[5],v[4],v[3],v[2],v[1],v[0],analog_run,uv_ok,load_ready);
    cc load_i(VPWR,VGND,vtest,vsense,en_i,i[4],i[3],i[2],i[1],i[0],load_ready);
`else
    cv source_i(VPWR,VGND,vtest,en_v,v[5],v[4],v[3],v[2],v[1],v[0]);
    cc load_i(VPWR,VGND,vtest,vsense,en_i,i[4],i[3],i[2],i[1],i[0]);
`endif
    adc adc_i(VPWR,VGND,vtest,vsense,ch,track,cmp,a[8],a[7],a[6],a[5],a[4],a[3],a[2],a[1],a[0]);
    assign uo_out={6'b0,debug_tx,drdy};
    assign uio_out={7'b0,miso};
    assign uio_oe={7'b0,oe};
endmodule
