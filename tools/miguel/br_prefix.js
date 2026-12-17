// Decode a (possibly truncated) Brotli stream into at most <max> raw bytes.
// Usage: node br_prefix.js <input.br> <output-prefix> <max-bytes>
// Stops as soon as <max> bytes are written. A truncated stream is expected.
const fs = require("fs");
const zlib = require("zlib");
const [, , inp, outp, maxArg] = process.argv;
const maxOut = parseInt(maxArg, 10);
const out = fs.createWriteStream(outp);
const dec = zlib.createBrotliDecompress();
let n = 0;
let done = false;
function finish(rc) {
  if (done) return;
  done = true;
  out.end(() => process.exit(rc));
}
dec.on("data", (c) => {
  if (n >= maxOut) { dec.destroy(); finish(0); return; }
  const take = Math.min(c.length, maxOut - n);
  out.write(c.subarray(0, take));
  n += take;
  if (n >= maxOut) { dec.destroy(); finish(0); }
});
dec.on("end", () => { console.error("END raw=" + n); finish(0); });
dec.on("error", (e) => { console.error("ERR " + e.message + " raw=" + n); finish(n > 0 ? 0 : 1); });
fs.createReadStream(inp).pipe(dec);
