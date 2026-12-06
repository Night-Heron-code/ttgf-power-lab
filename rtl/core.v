// Digital area prototype. Analog macro pins are observable synthesis boundaries.
module lab_core (
    input wire clk, rst_n,
    input wire wr, select_reg,
    input wire [2:0] addr,
    input wire [7:0] wdata,
    output reg [7:0] rdata,
    input wire comparator,
    output reg [4:0] vset, iset,
    output wire source_on, load_on, track, current_range,
    output reg [5:0] trial,
    output wire drdy,
    output wire sample_valid,
    output wire [7:0] sample_seq,
    output wire [5:0] sample_v, sample_i
);
    reg [2:0] ctrl;
    reg [4:0] staged_v;
    reg [13:0] timer;
    reg [5:0] mask, measured_v, latest_v, latest_i, snap_v, snap_i;
    reg [7:0] seq, snap_seq;
    reg [1:0] phase;
    reg channel, valid;
    localparam IDLE=0, ACQUIRE=1, DECIDE=2;
    assign source_on = ctrl[0];
    assign load_on = ctrl[1] && ctrl[0];
    assign track = phase == ACQUIRE;
    assign current_range = channel;
    assign drdy = seq[0]; // toggles on every published pair
    wire [5:0] accepted = comparator ? trial : (trial & ~mask);
    // Same edge that publishes the I conversion together with the preceding V.
    assign sample_valid = ctrl[2] && timer != 0 && timer[4:0] == 0 &&
                          phase == DECIDE && mask == 1 && channel;
    assign sample_seq = seq + 1'b1;
    assign sample_v = measured_v;
    assign sample_i = accepted;

    always @* begin
        case (addr)
            0: rdata = {5'd0,ctrl};
            1: rdata = {3'd0,staged_v};
            2: rdata = {3'd0,iset};
            3: rdata = {6'd0,valid,phase != IDLE};
            4: rdata = snap_seq;
            5: rdata = {2'd0,snap_v};
            6: rdata = {2'd0,snap_i};
            default: rdata = 0;
        endcase
    end
    always @(posedge clk) begin
        if (!rst_n) begin
            ctrl <= 0; staged_v <= 0; vset <= 0; iset <= 0;
            timer <= 0; phase <= IDLE; channel <= 0; mask <= 0; trial <= 0;
            valid <= 0; seq <= 0; measured_v <= 0; latest_v <= 0; latest_i <= 0;
            snap_seq <= 0; snap_v <= 0; snap_i <= 0;
        end else begin
            if (wr) begin
                case (addr)
                    0: ctrl <= wdata[2:0];
                    1: staged_v <= wdata[4:0];
                    2: begin vset <= staged_v; iset <= wdata[4:0]; end
                endcase
            end
            if (select_reg && addr == 4) begin
                snap_seq <= seq; snap_v <= latest_v; snap_i <= latest_i;
            end
            if (!ctrl[2]) begin
                timer <= 0; phase <= IDLE; channel <= 0;
            end else begin
                timer <= timer + 1'b1;
                if (timer == 0) begin
                    channel <= 0; phase <= ACQUIRE;
                end else if (timer[4:0] == 0) begin
                    case (phase)
                        ACQUIRE: begin mask <= 32; trial <= 32; phase <= DECIDE; end
                        DECIDE: begin
                            if (mask == 1) begin
                                if (!channel) begin
                                    measured_v <= accepted; channel <= 1; phase <= ACQUIRE;
                                end else begin
                                    latest_v <= measured_v; latest_i <= accepted;
                                    seq <= sample_seq; valid <= 1; phase <= IDLE;
                                end
                            end else begin
                                mask <= mask >> 1; trial <= accepted | (mask >> 1);
                            end
                        end
                    endcase
                end
            end
        end
    end
endmodule
