`timescale 1ns/1ps

module fifo_tb;
  parameter int ADDR_BITS = 3;
  localparam int DEPTH = 2 ** ADDR_BITS;
  logic reset_n = 1, wclk = 0, rclk = 0, push = 0, pop = 0;
  logic full, empty, wready, rready, data_valid;
  logic [15:0] data_in = 0, data_out;
  int write_half=3, read_half=7, duration=480, seed=42;
  int active_until, finish_at, tick, head=0, tail=0, blocked_w=0, blocked_r=0, high=0;
  bit w_edge, r_edge, took_w, took_r, offered_w, offered_r;
  logic [31:0] rng;
  logic [15:0] expected [0:4095];
  logic [15:0] want;
  logic [ADDR_BITS:0] prior_wgray, prior_rgray, w_change, r_change;

  async_fifo #(.ADDR_BITS(ADDR_BITS)) dut (.*);

  function automatic logic [31:0] step(input logic [31:0] value);
    logic [31:0] x;
    x = value ^ (value << 13);
    x = x ^ (x >> 17);
    step = x ^ (x << 5);
  endfunction

  initial begin
    if ($value$plusargs("write_half=%d", write_half)) begin end
    if ($value$plusargs("read_half=%d", read_half)) begin end
    if ($value$plusargs("duration=%d", duration)) begin end
    if ($value$plusargs("seed=%d", seed)) begin end
    if (write_half < 2 || read_half < 2 || duration < 160 || duration > 1400 || seed < 1)
      $fatal(1,"Invalid test parameters");
    rng = seed;
    active_until = duration + 45;
    finish_at = active_until + (DEPTH + 5) * (read_half * 2);
    #1 reset_n = 0;
    for (tick = 2; tick <= finish_at; tick++) begin
      #0.9;
      if (tick == 33) reset_n = 1;
      w_edge = tick % write_half == 0 && !wclk;
      r_edge = tick % read_half == 0 && !rclk;
      offered_w = 0;
      offered_r = 0;
      if (w_edge) begin
        rng = step(rng);
        offered_w = (tick < active_until) && wready && (rng[2:0] != 0);
        push = offered_w;
        data_in = tail + 1;
      end
      if (r_edge) begin
        rng = step(rng);
        offered_r = rready && ((tick >= active_until) || (rng[1:0] != 1));
        pop = offered_r;
      end
      took_w = offered_w && !full;
      took_r = offered_r && !empty;
      prior_wgray = dut.wgray;
      prior_rgray = dut.rgray;
      if (offered_w && !took_w) blocked_w++;
      if (offered_r && !took_r) blocked_r++;
      if (took_w && tail - head >= DEPTH) $fatal(1, "FIFO exceeded depth");
      if (took_r) begin
        if (head == tail) $fatal(1, "Read accepted on empty reference queue");
        want = expected[head];
        head++;
      end
      if (took_w) begin
        expected[tail] = data_in;
        tail++;
      end
      if (tail - head > high) high = tail - head;
      // Allow combinational next-state logic to settle before either clock edge.
      #0.05;
      if (tick % write_half == 0) wclk = ~wclk;
      if (tick % read_half == 0) rclk = ~rclk;
      #0.05;
      w_change = prior_wgray ^ dut.wgray;
      r_change = prior_rgray ^ dut.rgray;
      if (wready && w_edge && (w_change & (w_change - 1)) != 0) $fatal(1,"Write Gray pointer changed multiple bits");
      if (rready && r_edge && (r_change & (r_change - 1)) != 0) $fatal(1,"Read Gray pointer changed multiple bits");
      if (r_edge && rready && data_valid !== took_r) $fatal(1,"Unexpected read-valid result");
      if (took_r && data_out !== want) $fatal(1,"Data reordered or corrupted");
      if (w_edge || r_edge)
        $display("EVENT,%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d",
          tick,w_edge,r_edge,offered_w,offered_r,took_w,took_r,tail-head,
          took_w ? data_in : 16'b0,took_r ? data_out : 16'b0);
    end
    if (tail == 0 || head != tail) $fatal(1,"FIFO failed to drain");
    $display("PASS,%0d,%0d,%0d,%0d,%0d",tail,head,blocked_w,blocked_r,high);
    $finish;
  end
endmodule
