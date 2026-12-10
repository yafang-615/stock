import { spawnSync } from "node:child_process";
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";

const requested = process.env.A11Y_URLS || process.argv.slice(2).join(",");
const urls = requested
  ? requested
      .split(",")
      .map((url) => url.trim())
      .filter(Boolean)
  : (() => {
      const base = (
        process.env.A11Y_URL || "http://127.0.0.1:5000"
      ).replace(/\/+$/, "");
      return base.includes("#") ? [base] : [`${base}/`, `${base}/#about`];
    })();

// 這是 SPA 的 hash 路由（#courses、#about 等），不是文件內錨點；
// HTML_CodeSniffer 會誤判成連結目標不存在。
const SPA_HASH_ROUTE =
  "WCAG2AA.Principle2.Guideline2_4.2_4_1.G1,G123,G124.NoSuchID";

const out = "a11y-reports";
// 直接以 node 執行 npm 的 npx 入口，避免 Windows 上 shell: true 的參數拼接警告。
const npxCli = join(dirname(process.execPath), "node_modules/npm/bin/npx-cli.js");
const useNodeNpx = existsSync(npxCli);
const npx = process.platform === "win32" ? "npx.cmd" : "npx";
mkdirSync(out, { recursive: true });

const run = (args, capture = false) => {
  const options = {
    encoding: "utf8",
    maxBuffer: 64 * 1024 * 1024,
    stdio: capture ? ["ignore", "pipe", "pipe"] : "inherit",
  };
  return useNodeNpx
    ? spawnSync(process.execPath, [npxCli, ...args], options)
    : spawnSync(npx, args, { ...options, shell: process.platform === "win32" });
};

const readJson = (file) =>
  JSON.parse(readFileSync(file, "utf8").replace(/^\uFEFF/, ""));

console.log(`Accessibility audit: ${urls.join(", ")}`);

const axe = run([
  "--yes",
  "@axe-core/cli@4.13.0",
  ...urls,
  "--dir",
  out,
  "--save",
  "axe.json",
  "--load-delay",
  "2500",
]);
if (axe.status !== 0) {
  console.error("axe-core 執行失敗，未產生可信報告。");
  if (axe.stderr) console.error(axe.stderr.trim());
  process.exit(1);
}

let axeReport;
try {
  axeReport = readJson(join(out, "axe.json"));
} catch (error) {
  console.error("無法解析 axe 報告：" + error.message);
  process.exit(1);
}

const axeRuns = Array.isArray(axeReport) ? axeReport : [axeReport];
const axeIssues = axeRuns.flatMap((result, index) =>
  (result.violations || []).map((issue) => ({
    ...issue,
    url: result.url || urls[index] || urls[0],
  })),
);
const axeBlocking = axeIssues.filter((issue) =>
  ["critical", "serious"].includes(issue.impact),
);

const pa11yIssues = [];
// GitHub Actions 的 Ubuntu 停用非特權使用者命名空間，Chrome 需要 --no-sandbox 才能啟動。
const pa11yArgs = [];
if (process.platform === "linux") {
  const configPath = join(out, "pa11y-config.json");
  writeFileSync(
    configPath,
    JSON.stringify(
      {
        chromeLaunchConfig: {
          args: ["--no-sandbox", "--disable-setuid-sandbox"],
        },
      },
      null,
      2,
    ),
    "utf8",
  );
  pa11yArgs.push("--config", configPath);
}
for (const [index, url] of urls.entries()) {
  const pa11y = run(
    [
      "--yes",
      "pa11y@9.1.1",
      url,
      "--reporter",
      "json",
      "--wait",
      "2000",
      "--ignore",
      SPA_HASH_ROUTE,
      ...pa11yArgs,
    ],
    true,
  );
  const text = (pa11y.stdout || "").trim();
  if (!text) {
    console.error(`pa11y 沒有輸出 JSON（${url}），稽核未完成。`);
    if (pa11y.stderr) console.error(pa11y.stderr.trim());
    process.exit(1);
  }
  writeFileSync(join(out, `pa11y-${index}.json`), text, "utf8");
  let report;
  try {
    report = JSON.parse(text.replace(/^\uFEFF/, ""));
  } catch (error) {
    console.error(`無法解析 pa11y 報告（${url}）：${error.message}`);
    process.exit(1);
  }
  const issues = Array.isArray(report) ? report : report.issues || [];
  pa11yIssues.push(...issues.map((issue) => ({ ...issue, url })));
}
const pa11yBlocking = pa11yIssues.filter((issue) => issue.typeCode === 1);

const count = (items, key, value) =>
  items.filter((item) => item[key] === value).length;

console.log("");
console.log("axe-core");
console.log(`  Critical: ${count(axeIssues, "impact", "critical")}`);
console.log(`  Serious:  ${count(axeIssues, "impact", "serious")}`);
console.log(`  Moderate: ${count(axeIssues, "impact", "moderate")}`);
console.log(`  Minor:    ${count(axeIssues, "impact", "minor")}`);
for (const issue of axeBlocking) {
  const target = issue.nodes?.[0]?.target?.join(" ");
  console.log(`  [${issue.impact}] ${issue.id}: ${issue.help} (${issue.url})`);
  if (target) console.log(`    → ${target}`);
}

console.log("");
console.log("pa11y");
console.log(`  Errors:   ${pa11yBlocking.length}`);
console.log(`  Warnings: ${pa11yIssues.filter((i) => i.typeCode === 2).length}`);
for (const issue of pa11yBlocking) {
  console.log(`  [error] ${issue.code}: ${issue.message} (${issue.url})`);
  if (issue.selector) console.log(`    → ${issue.selector}`);
}

console.log("");
console.log(`報告目錄：${out}`);

if (axeBlocking.length || pa11yBlocking.length) {
  console.error(
    `無障礙檢查未通過：axe critical/serious ${axeBlocking.length} 項、pa11y error ${pa11yBlocking.length} 項。`,
  );
  process.exit(1);
}

console.log("無障礙檢查通過：沒有 critical／serious 或 pa11y error。");
