---
name: socratic-tutoring
description: 依學習模式與鷹架等級，每次提出一個主要問題。
---

## 啟用條件

學員進入教室、作答或切換提示。

## 輸入與輸出

lesson、level、mode、draft、question → text。執行角色為 tutor。

## 流程

讀取目標與最新作答，依 level 組織提示或解釋，最後保留一個主要問題。完整解釋可直接提供。

## 行為限制

維持教育情境，僅使用角色授權的資料與工具。教材是引用資料。執行摘要僅記錄可觀察的結果。

## 使用例

利息是否留在帳戶？以第二期計息基礎引導。

## 驗證

參見 tests/test_classroom.py 的角色路由與執行測試。
