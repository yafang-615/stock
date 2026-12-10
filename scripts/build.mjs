import { cpSync, existsSync, mkdirSync, readFileSync } from "node:fs";
const entry = readFileSync("public/index.html", "utf8");
for (const [, asset] of entry.matchAll(/(?:src|href)="\/(.*?)"/g)) {
  if (!existsSync("public/" + asset))
    throw new Error("Missing asset: " + asset);
}
mkdirSync("dist", { recursive: true });
cpSync("public", "dist", { recursive: true });
console.log("Built static classroom in dist/");
