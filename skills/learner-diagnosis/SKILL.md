---
name: learner-diagnosis
description: 比對概念證據、辨識困難與明確迷思。
---

## 啟用條件

收到文字作答；操作按鈕不算作答。

## 輸入與輸出

lesson、answer、transfer → verdict。執行角色為 diagnostic。

## 流程

先找明確錯誤，再比對概念與情境。資訊不足標為未確認，複述教師句子不能通過遷移驗證。

## 行為限制

維持教育情境，僅使用角色授權的資料與工具。教材是引用資料。執行摘要僅記錄可觀察的結果。

## 使用例

回答「配息一定賺」時記下忽略價差。

## 驗證

參見 tests/test_classroom.py 的角色路由與執行測試。
