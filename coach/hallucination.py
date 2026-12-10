import re
from typing import Optional

from .common import Problem

HIGH_RISK = [
    ("保證／穩賺承諾", r"穩賺|保證獲利|保證賺|零風險|穩賠不賺|包賺"),
    ("誇大或未附期間報酬", r"年化\s*\d+\s*%|穩拿\s*\d+\s*%|翻倍|暴漲"),
    ("直接買賣或下單暗示", r"趕快買進|All\s*in|all\s*in|現在就買|閉眼買|直接加碼"),
]

MEDIUM_RISK = [
    ("配息／報酬／法規細節需核對", r"配息率|填息|淨值|折溢價|免稅|稅率|扣繳|金管會"),
]


def analyze_claim(claim_text: str, docs: Optional[dict] = None):
    text = (claim_text or "").strip()
    if not text:
        raise Problem("請提供要查核的理財敘述。")

    flags = []
    high_hits = 0
    medium_hits = 0

    for category, pattern in HIGH_RISK:
        for match in re.finditer(pattern, text, re.IGNORECASE):
            high_hits += 1
            flags.append({
                "category": category,
                "excerpt": match.group(0),
                "reason": "高風險理財敘述易產生誤導或幻覺，需核對實際風險與統計期間。",
            })
            if len(flags) >= 6:
                break
        if len(flags) >= 6:
            break

    if len(flags) < 6:
        for category, pattern in MEDIUM_RISK:
            for match in re.finditer(pattern, text, re.IGNORECASE):
                medium_hits += 1
                flags.append({
                    "category": category,
                    "excerpt": match.group(0),
                    "reason": "涉及配息、估值或稅制法規用語，需比對官方文件與最新公告。",
                })
                if len(flags) >= 6:
                    break
            if len(flags) >= 6:
                break

    risk_level = "high" if high_hits > 0 else ("medium" if medium_hits > 0 else "low")
    checklist = [
        {
            "source": "公開資訊觀測站 / 投信公開說明書",
            "target": "核對基金或 ETF 投資策略、費用率、配息來源與歷史績效區間",
        },
        {
            "source": "金融監督管理委員會 / 財政部稅務入口網",
            "target": "確認相關金融商品規範、投資人保護資訊與最新稅制規定",
        },
    ]
    if docs:
        first_doc = next(iter(docs.values()))
        checklist.append({
            "source": "工作階段教材：" + str(first_doc.get("name") or "已上傳教材"),
            "target": "比對教材原文段落與數字是否與敘述一致",
        })

    output = {
        "riskLevel": risk_level,
        "flags": flags,
        "verificationChecklist": checklist[:6],
        "disclaimer": "本查核結果僅供理財教育與資訊檢核參考，不構成個別投資建議或買賣指示。",
    }
    return output, f"風險等級 {risk_level}，偵測 {len(flags)} 項可疑訊號"
