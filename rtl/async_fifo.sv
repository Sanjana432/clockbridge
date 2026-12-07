module async_fifo #(
  parameter int ADDR_BITS = 3,
  parameter int WIDTH = 16
) (
  input  logic             reset_n,
  input  logic             wclk,
  input  logic             rclk,
  input  logic             push,
  input  logic             pop,
  input  logic [WIDTH-1:0] data_in,
  output logic             full,
  output logic             empty,
  output logic             wready,
  output logic             rready,
  output logic             data_valid,
  output logic [WIDTH-1:0] data_out
);
  localparam int DEPTH = 2 ** ADDR_BITS;
  logic [WIDTH-1:0] data [0:DEPTH-1];
  (* ASYNC_REG = "TRUE" *) logic [1:0] wreset, rreset;
  logic [ADDR_BITS:0] wbin, rbin, wgray, rgray;
  (* ASYNC_REG = "TRUE" *) logic [ADDR_BITS:0] r_in_w1, r_in_w2, w_in_r1, w_in_r2;
  logic [ADDR_BITS:0] next_write, next_read, next_wgray, next_rgray;
  logic accept_write, accept_read;

  assign wready = wreset[1];
  assign rready = rreset[1];
  assign accept_write = push && !full && wready;
  assign accept_read = pop && !empty && rready;
  assign next_write = wbin + accept_write;
  assign next_read = rbin + accept_read;
  assign next_wgray = next_write ^ (next_write >> 1);
  assign next_rgray = next_read ^ (next_read >> 1);

  always_ff @(posedge wclk or negedge reset_n)
    if (!reset_n) wreset <= '0;
    else wreset <= {wreset[0], 1'b1};

  always_ff @(posedge rclk or negedge reset_n)
    if (!reset_n) rreset <= '0;
    else rreset <= {rreset[0], 1'b1};

  always_ff @(posedge wclk or negedge wready) begin
    if (!wready) begin
      r_in_w1 <= '0;
      r_in_w2 <= '0;
      wbin <= '0;
      wgray <= '0;
      full <= 1'b0;
    end else begin
      r_in_w1 <= rgray;
      r_in_w2 <= r_in_w1;
      wbin <= next_write;
      wgray <= next_wgray;
      full <= next_wgray == {~r_in_w2[ADDR_BITS:ADDR_BITS-1], r_in_w2[ADDR_BITS-2:0]};
    end
  end

  always_ff @(posedge wclk)
    if (accept_write) data[wbin[ADDR_BITS-1:0]] <= data_in;

  always_ff @(posedge rclk or negedge rready) begin
    if (!rready) begin
      w_in_r1 <= '0;
      w_in_r2 <= '0;
      rbin <= '0;
      rgray <= '0;
      empty <= 1'b1;
      data_valid <= 1'b0;
      data_out <= '0;
    end else begin
      w_in_r1 <= wgray;
      w_in_r2 <= w_in_r1;
      rbin <= next_read;
      rgray <= next_rgray;
      empty <= next_rgray == w_in_r2;
      data_valid <= accept_read;
      if (accept_read) data_out <= data[rbin[ADDR_BITS-1:0]];
    end
  end
endmodule
