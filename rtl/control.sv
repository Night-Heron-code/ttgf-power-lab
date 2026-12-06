// Trial floorplan digital partition. The analog-facing nets are macro terminals.
module lab_control #(parameter DBG_TX=0, parameter WATCH_BITS=20) (
    input wire clk, rst_n, ena, permit, sclk, cs_n, mosi, comparator,
    output wire miso, miso_oe, drdy, dbg_tx,
    output wire source_on, load_on, track, channel,
    output wire [5:0] vbits, output wire [4:0] ibits, output wire [8:0] abits
`ifdef AUTO_RECOVERY
    ,input wire uv_ok, load_ready
`endif
);
    wire reset_n = ena && rst_n;
    reg [1:0] sync_clk, sync_cs, sync_data;
    always @(posedge clk or negedge reset_n) begin
        if (!reset_n) begin sync_clk<=0; sync_cs<=3; sync_data<=0; end
        else begin
            sync_clk<={sync_clk[0],sclk}; sync_cs<={sync_cs[0],cs_n};
            sync_data<={sync_data[0],mosi};
        end
    end
    wire [6:0] address;
    wire [7:0] read_data, core_data, data;
    wire write_valid, src_req, load_req;
    wire [4:0] vset;
    wire [5:0] trial, sv, si;
    wire [7:0] seq;
    wire publish;
    wire selected = address < 8;
    wire ctrl_write = write_valid && address == 0;
    wire keyed = data[7:3] == 5'b10100;
    wire arm_reset_n = reset_n && permit;
    reg [1:0] permit_sync;
    reg armed;
    reg [WATCH_BITS-1:0] lease;
    always @(posedge clk or negedge arm_reset_n) begin
        if (!arm_reset_n) permit_sync<=0;
        else permit_sync<={permit_sync[0],1'b1};
    end
    always @(posedge clk or negedge arm_reset_n) begin
        if (!arm_reset_n) begin armed<=0; lease<=0; end
        else if (ctrl_write) begin
            armed<=keyed && data[0] && permit_sync[1];
            lease<=0;
        end else if (armed) begin
            if (&lease) armed<=0;
            else lease<=lease+1'b1;
        end
    end
    assign source_on=arm_reset_n && armed && src_req;
    assign load_on=source_on && load_req;
    assign vbits={vset[4],~vset[4],vset[3:0]};
    assign abits=channel ? {3'b0,trial} : {trial,3'b0};
    assign miso_oe=reset_n && !cs_n;
`ifdef AUTO_RECOVERY
    (* async_reg = "true" *) reg [1:0] uv_sync, ready_sync;
    always @(posedge clk or negedge reset_n) begin
        if (!reset_n) begin uv_sync<=0; ready_sync<=0; end
        else begin uv_sync<={uv_sync[0],uv_ok}; ready_sync<={ready_sync[0],load_ready}; end
    end
    wire [3:0] recovery_status={2'b0,source_on && !ready_sync[1],source_on && !uv_sync[1]};
`else
    wire [3:0] recovery_status=0;
`endif
    assign read_data=!selected ? 0 : address==7 ? 8'h53 :
                     address==3 ? {recovery_status,load_on,source_on,core_data[1:0]} : core_data;
    spi_reg #(.ADDR_W(7)) peripheral(
        .clk(clk),.rstb(reset_n),.ena(1'b1),.mode(2'b00),
        .spi_mosi(sync_data[1]),.spi_miso(miso),.spi_clk(sync_clk[1]),
        .spi_cs_n(sync_cs[1]),.reg_addr(address),.reg_data_i(read_data),
        .reg_data_o(data),.reg_data_o_dv(write_valid),.status(8'h53));
    lab_core core(clk,reset_n,write_valid && selected && (!ctrl_write || keyed || data==0),
                  write_valid && address==4,address[2:0],data,core_data,comparator,
                  vset,ibits,src_req,load_req,track,channel,trial,drdy,publish,seq,sv,si);
    generate if (DBG_TX) begin
        lab_dbg_tx debug_port(clk,reset_n,publish,seq,sv,si,source_on,load_on,dbg_tx);
    end else assign dbg_tx=1'b0;
    endgenerate
endmodule
