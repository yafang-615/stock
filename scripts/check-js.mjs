import { readdirSync } from "node:fs";
import { execFileSync } from "node:child_process";
for (const dir of ["public", "scripts", "tests"]) {
  for (const name of readdirSync(dir).filter((name) => name.endsWith(".mjs"))) {
    execFileSync(process.execPath, ["--check", dir + "/" + name], {
      stdio: "inherit",
    });
  }
}
