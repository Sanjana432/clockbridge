# Engineering walkthrough

## Reproduce the comparison

Use the [README setup](README.md) to start the bundled demo and run the checks.

Run the asynchronous FIFO scoreboard against unequal read and write clocks. Include a fast writer, a fast reader, and randomized backpressure.

## Verify the result

Accepted data must emerge in order with neither duplication nor loss. Full and empty transitions should follow synchronized pointers rather than instantaneous remote counters.

## Explain the tradeoff

Simulation checks the digital protocol. It cannot measure the probability of metastability. Implementation constraints and static clock-domain crossing review remain necessary.
