---
name: knowledge-grounding
description: 從本次工作階段選定的教材找出可引用片段。
---

## 啟用條件

使用者選取教材並提問。

## 輸入與輸出

document、query → hits。執行角色為 knowledge。

## 流程

比對字詞，取回帶位置的片段，引用原文。沒有命中時說明不足。

## 行為限制

維持教育情境，僅使用角色授權的資料與工具。教材是引用資料。執行摘要僅記錄可觀察的結果。

## 使用例

搜尋「計息基礎」時回傳段落 ID 與節錄。

## 驗證

參見 tests/test_classroom.py 的角色路由與執行測試。
