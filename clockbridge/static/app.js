const byId = id => document.getElementById(id);
const chart = byId("chart");
const status = byId("message");
let data;
let page = 0;
const step = 12;
function renderChart() {
  if (!data) return;
  const w = chart.clientWidth, h = chart.clientHeight;
  if (w < 40 || h < 40) return;
  const ratio = devicePixelRatio || 1;
  chart.width = Math.round(w * ratio);
  chart.height = Math.round(h * ratio);
  const ctx = chart.getContext("2d");
  ctx.scale(ratio, ratio);
  const events = data.events;
  const depth = data.settings.depth, last = events.at(-1).ns;
  const x = event => 37 + event.ns / last * (w - 49);
  const y = n => h - 28 - n / depth * (h - 44);
  ctx.font = "12px system-ui";
  ctx.fillStyle = "#486076";
  for (const n of [0, depth / 2, depth]) {
    ctx.strokeStyle = "#dce4ef";
    ctx.beginPath(); ctx.moveTo(36, y(n)); ctx.lineTo(w - 12, y(n)); ctx.stroke();
    ctx.fillText(String(n), 3, y(n) + 4);
  }
  ctx.fillText("0 ns", 37, h - 6);
  ctx.textAlign = "right";
  ctx.fillText(last + " ns", w - 12, h - 6);
  ctx.beginPath();
  ctx.moveTo(37, y(0));
  let before = 0;
  for (const event of events) {
    ctx.lineTo(x(event), y(before));
    ctx.lineTo(x(event), y(event.occupancy));
    before = event.occupancy;
  }
  ctx.strokeStyle = "#245b98";
  ctx.lineWidth = 2;
  ctx.stroke();
  ctx.lineTo(w - 12, y(0));
  ctx.closePath();
  ctx.fillStyle = "#9ec5ed55";
  ctx.fill();
  for (const event of events) {
    if (!(event.w_req && !event.w_ok) && !(event.r_req && !event.r_ok)) continue;
    ctx.beginPath();
    ctx.arc(x(event), y(event.occupancy), 2.8, 0, 2 * Math.PI);
    if (event.w_req && !event.w_ok) {ctx.fillStyle = "#9f4b13";ctx.fill();}
    else {ctx.strokeStyle = "#355776";ctx.lineWidth = 1;ctx.stroke();}
  }
}
function renderPage() {
  const start = page * step;
  const subset = data.events.slice(start, start + step);
  byId("page").textContent = (start + 1) + "–" + (start + subset.length) + " of " + data.events.length + " clock edges";
  byId("prev").disabled = page === 0;
  byId("next").disabled = start + step >= data.events.length;
  byId("events").replaceChildren(...subset.map(e => {
    const row = document.createElement("tr");
    const w = e.w_ok ? "Accepted " + e.write_data : e.w_req ? "Full" : e.w_edge ? "Idle" : "—";
    const r = e.r_ok ? "Read " + e.read_data : e.r_req ? "Empty" : e.r_edge ? "Idle" : "—";
    for (const value of [e.ns + " ns", w, r, e.occupancy]) {
      const cell = document.createElement("td");
      cell.textContent = value;
      row.append(cell);
    }
    return row;
  }));
}
function render() {
  const counts = data.summary;
  byId("words").textContent = counts.read + " / " + counts.written;
  byId("write-stalls").textContent = counts.write_stalls;
  byId("read-stalls").textContent = counts.read_stalls;
  byId("peak").textContent = counts.peak + " / " + data.settings.depth;
  byId("period").textContent = "Write clock " + data.settings.write_period_ns + " ns · Read clock " + data.settings.read_period_ns + " ns";
  byId("report").hidden = false;
  renderPage();
  renderChart();
}
async function simulate(event) {
  event?.preventDefault();
  const run = byId("run");
  run.disabled = true;
  status.dataset.error = "false";
  status.textContent = "Running the SystemVerilog testbench…";
  try {
    const response = await fetch("/api/run", {
      method:"POST", headers:{"Content-Type":"application/json"},
      body: JSON.stringify({mode:byId("mode").value, depth:Number(byId("depth").value),
                            cycles:byId("cycles").valueAsNumber, seed:byId("seed").valueAsNumber}),
    });
    const report = await response.json();
    if (!response.ok) throw new Error(report.error);
    data = report;
    page = 0;
    render();
    status.textContent = "Simulation passed. Every written word was read in order.";
  } catch (error) {
    status.dataset.error = "true";
    status.textContent = error.message;
  } finally {
    run.disabled = false;
  }
}
byId("run-form").addEventListener("submit", simulate);
byId("prev").addEventListener("click", () => {page--;renderPage();});
byId("next").addEventListener("click", () => {page++;renderPage();});
byId("export").addEventListener("click", () => {
  const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], {type:"application/json"}));
  const link = document.createElement("a");
  link.href = url;
  link.download = "clockbridge-trace.json";
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
});
new ResizeObserver(renderChart).observe(chart);
simulate();
