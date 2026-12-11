const alphabet = "abcdefghijklmnopqrstuvwxyz234567";

function base32ToHex(hash) {
  let hex = "";
  let bits = 0;
  let value = 0;
  for (const char of hash) {
    value = (value << 5) | alphabet.indexOf(char);
    bits += 5;
    if (bits >= 8) {
      bits -= 8;
      hex += ((value >> bits) & 255).toString(16).padStart(2, "0");
    }
  }
  return hex;
}

export function magnetHashes(link) {
  if (!/^magnet:\?/i.test(link)) return [];
  const hashes = [];
  for (const topic of new URL(link).searchParams.getAll("xt")) {
    const normalized = topic.toLowerCase();
    if (/^urn:btih:[a-f0-9]{40}$/.test(normalized)) hashes.push(normalized.slice(9));
    if (/^urn:btih:[a-z2-7]{32}$/.test(normalized)) hashes.push(base32ToHex(normalized.slice(9)));
    if (/^urn:btmh:1220[a-f0-9]{64}$/.test(normalized)) hashes.push(normalized.slice(13));
  }
  return hashes;
}
