export const tools = {
  compound: {
    name: "單利與複利",
    fields: [
      ["本金（元）", 10000, 1, 10000000],
      ["年利率（%）", 5, -50, 50],
      ["期間（年）", 10, 1, 60],
    ],
    series: ["單利", "複利"],
    formula: "單利 P(1＋rn)　複利 P(1＋r)ⁿ",
    assumption:
      "每年計息一次、固定利率、無追加投入與稅費。負利率單利僅作代數比較。",
    question: "延長相同年數時，兩條線的差距如何改變？",
  },
  inflation: {
    name: "通膨與購買力",
    fields: [
      ["現有金額（元）", 10000, 1, 10000000],
      ["年通膨率（%）", 3, -10, 30],
      ["期間（年）", 10, 1, 60],
    ],
    series: ["名目金額", "實質購買力"],
    formula: "實質購買力＝名目金額 ÷ (1＋通膨率)ⁿ",
    assumption: "固定價格成長率，持有現金且沒有利息。",
    question: "若金額不變，十年後可買到多少今天的商品？",
  },
  return: {
    name: "投資報酬與損益",
    fields: [
      ["每股買價（元）", 50, 1, 10000],
      ["每股賣價（元）", 47, 0, 10000],
      ["股數", 100, 1, 100000],
      ["每股股利（元）", 2, 0, 1000],
    ],
    series: ["投入成本", "賣出含息所得"],
    formula: "損益＝(賣價－買價＋股利) × 股數；報酬率＝損益 ÷ 投入成本",
    assumption: "一次買賣，忽略交易稅費。圖上兩點代表買入與賣出。",
    question: "股價下跌時，股利足夠抵銷價差嗎？",
  },
  allocation: {
    name: "資產配置概念",
    fields: [
      ["資產 A 比重（%）", 60, 0, 100],
      ["A 情境報酬（%）", 10, -100, 100],
      ["B 情境報酬（%）", -5, -100, 100],
    ],
    series: ["A 貢獻", "B 貢獻"],
    formula: "組合報酬＝w × rA＋(1－w) × rB",
    assumption:
      "兩種虛構資產、單一期間、不計稅費。圖中為加權報酬貢獻（百分點）。",
    question: "當 A、B 同時下跌時，調整權重能保證正報酬嗎？",
  },
};
export function simulate(id, values) {
  const spec = tools[id];
  if (
    !spec ||
    values.length !== spec.fields.length ||
    values.some(
      (v, i) =>
        !Number.isFinite(v) || v < spec.fields[i][2] || v > spec.fields[i][3],
    )
  )
    throw Error("請輸入範圍內的數字。");
  const [a, b, c, d] = values;
  if (["compound", "inflation", "return"].includes(id) && !Number.isInteger(c))
    throw Error("年數與股數需為整數。");
  if (id === "return")
    return {
      points: [
        [a * c, a * c],
        [a * c, (b + d) * c],
      ],
      value: (b - a + d) * c,
      unit: "元",
      note: "報酬率 " + (((b - a + d) / a) * 100).toFixed(2) + "%",
      axis: "買入 → 賣出",
    };
  if (id === "allocation")
    return {
      points: [
        [0, 0],
        [(a * b) / 100, ((100 - a) * c) / 100],
      ],
      value: (a * b + (100 - a) * c) / 100,
      unit: "%",
      note: "B 資產比重 " + (100 - a) + "%",
      axis: "期初 → 情境結果",
    };
  const points = Array.from({ length: c + 1 }, (_, n) =>
    id === "compound"
      ? [a * (1 + (b * n) / 100), a * (1 + b / 100) ** n]
      : [a, a / (1 + b / 100) ** n],
  );
  return {
    points,
    value: points.at(-1)[1],
    unit: "元",
    note: spec.series[1] + "期末值",
    axis: "第 0 年 → 第 " + c + " 年",
  };
}
