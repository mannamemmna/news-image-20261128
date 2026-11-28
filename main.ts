// The World Dispatch — news-image-20261128 entrypoint.
//
// Node 22, standard library only (node:fs, node:path).  The graded artifact of
// this competition is one PNG, and the PNG is drawn by generator.py: this
// program's whole job is to hand that image to the output directory, proving
// first that it is really a PNG, really under the byte cap and really within
// the pixel cap.  A page that cannot be opened by the judge is not a page, so
// the checks run before the copy and the program fails loudly instead of
// shipping a broken file.
//
// Run:  mkdir -p out && MAKEFUN_OUTPUT_DIR=out node main.ts
//
// The image itself counts as one line no transcript wrote: it is the output of
// `python3 generator.py entry.png`, which is deterministic (no clock, no RNG,
// no network) and carries its own layout guard, so the same copy always gives
// the same bytes.

import { readFileSync, writeFileSync, mkdirSync } from "node:fs";
import { join } from "node:path";

const FILE = "entry.png";
const MAX_BYTES = 1_048_576;
const MAX_SIDE = 1024;
const PNG_MAGIC = Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]);

function die(msg: string): never {
  console.error(`main.ts: ${msg}`);
  process.exit(1);
}

// The page ships beside this script, so read it by the script's own directory
// rather than by whatever working directory the runner happens to start in.
const here = new URL(".", import.meta.url).pathname;
const src = join(here, FILE);

let buf: Buffer;
try {
  buf = readFileSync(src);
} catch (e) {
  die(`cannot read ${src}: ${(e as Error).message}`);
}

// Everything the brief promises about the artifact, checked in one place:
// signature, byte cap, IHDR geometry against the side cap, and that the file
// closes on an IEND chunk.  Each failure names what the file is instead of
// what it should have been, and exits 1 before anything is written.
function validate(buf: Buffer): { width: number; height: number } {
  if (Buffer.compare(buf.subarray(0, 8), PNG_MAGIC) !== 0) {
    const got = Array.from(buf.subarray(0, 8), (b) => b.toString(16).padStart(2, "0")).join(" ");
    die(`${FILE} does not open with the PNG signature (got ${got})`);
  }
  if (buf.byteLength > MAX_BYTES) {
    die(`${FILE} is ${buf.byteLength} bytes, over the ${MAX_BYTES} byte cap`);
  }
  // IHDR sits right after the signature and a four-byte chunk length, then the
  // word "IHDR", then width and height as big-endian 32-bit integers.
  if (buf.byteLength < 24 || buf.toString("ascii", 12, 16) !== "IHDR") {
    die(`${FILE} has no IHDR chunk where a PNG must have one`);
  }
  const width = buf.readUInt32BE(16);
  const height = buf.readUInt32BE(20);
  if (width === 0 || height === 0) {
    die(`${FILE} declares a zero side: ${width}x${height}`);
  }
  if (width > MAX_SIDE || height > MAX_SIDE) {
    die(`${FILE} is ${width}x${height}, over the ${MAX_SIDE}px side cap`);
  }
  if (!buf.subarray(buf.byteLength - 8).toString("ascii").includes("IEND")) {
    die(`${FILE} does not end on an IEND chunk — the page is truncated`);
  }
  return { width, height };
}

const { width, height } = validate(buf);

const outDir = process.env.MAKEFUN_OUTPUT_DIR ?? "/output";
mkdirSync(outDir, { recursive: true });
const dest = join(outDir, FILE);
writeFileSync(dest, buf);

console.log(`${dest}: ${width}x${height}, ${buf.byteLength} bytes — copied from ${src}`);
