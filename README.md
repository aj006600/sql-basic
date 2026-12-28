# SQL 基礎快速上手

> **重整中**：新版一章一章從舊版搬過來，只留面試會考、容易答錯的內容，太細的不收。

舊版的完整內容在 [legacy/](legacy/README.md)，新版完成後會移除。

## 驗證

每段 SQL 都實際執行過，結果表格和錯誤訊息是 **SQLite 3.50.4**（Python 3.13.7 的 `sqlite3` 模組）的真實結果：

```bash
python3 scripts/verify.py            # 檢查新版的章節
python3 scripts/verify.py --update   # 用實際執行結果改寫輸出
```
