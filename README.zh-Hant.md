<p align="center">
  <img src="assets/logo.svg" width="72" alt="Paper Desk 標誌">
</p>

<h1 align="center">Paper Desk（模擬交易臺）</h1>

<p align="center"><b>簡體中文</b> | <a href="README.en.md">English</a> | <a href="README.zh-Hant.md">繁體中文</a></p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white" alt="Python 3.11+">
  <img src="https://img.shields.io/badge/license-MIT-green" alt="許可證: MIT">
  <img src="https://img.shields.io/badge/tests-12%20passing-brightgreen" alt="測試: 12 個全過">
</p>

**Paper Desk 是一個美股期權的模擬交易臺。它能記模擬交易，下不了真單。**

它是一套更大的模擬交易系統的公開骨架。那套系統在私下運行，環節比這裡多（見下面「和真系統的對應關係」）。這個倉庫只留下最核心的一段：策略提出交易，檢查通過，才記進模擬賬本。

在這裡，策略只能提出建議。建議不是訂單。兩個檢查員都點頭，建議才會被寫進賬本，而且只寫一次。後來的報價會算出這筆交易的模擬盈虧。

它不連券商，沒有真實行情。演示全程離線，讀的是一份編造的報價文件。

![Paper Desk 的網頁版](assets/screenshot.png)

## 演示代碼的流程

下面是這個演示程序自己的流程，是簡化版，不是真系統的全貌：

```mermaid
flowchart LR
    A["1. 一條報價進來<br/>來自一份編造的樣本文件"] --> B["2. 策略提出一筆交易<br/>這只是建議，不是訂單"]
    B --> C{"3. 檢查員 A<br/>數據完整嗎？"}
    C -->|不完整| X["什麼都不記"]
    C -->|完整| D{"4. 檢查員 B<br/>最大虧損明確嗎？"}
    D -->|不明確| X
    D -->|明確| E["5. 交易寫進模擬賬本<br/>只寫一次"]
    E --> F["6. 後來的報價到了<br/>標出模擬盈虧"]
```

道理很簡單：任何一個程序都不能自己說了算。每一步都能把交易攔下來。缺了價格，絕不猜一個填上。

## 跑一遍演示

需要 Python 3.11 或更新版本。不用安裝任何第三方包。

```bash
git clone https://github.com/licai666/paper-desk.git
cd paper-desk
python -m paper_desk
```

屏幕上會打印這些：

```text
Paper Desk demo
Dataset: SYNTHETIC SAMPLE
File: synthetic_flow.json
Gaps: 0
Family debit_family: propose
Family abstain_family: abstain
Risk debit_family:syn-001: accept (all checks passed)
Paper fill debit_family:syn-001 SYN-20260619-C-100 limit 1.35 (SYNTHETIC)
Mark debit_family:syn-001: 1.10 from syn-002 (synthetic quote)
Live routing is off. No account figure is computed.
```

剛才發生了什麼，大白話版：

1. 樣本文件裡有兩條編造的報價，都是同一張假看漲期權。第一條：買價 1.20，賣價 1.35。十五分鐘後：買價 1.10，賣價 1.25。
2. 一個示例策略提出交易：買入這張期權。它最多虧掉付出的 1.35。另一個策略放棄，它永遠放棄。
3. 檢查員 A 確認數據完整。檢查員 B 確認最大虧損是個明確的數。風控閘門放行。
4. 交易以 1.35 寫進模擬賬本，只寫一次。
5. 第二條報價把它標成 1.10。賬面上這筆交易虧了。現實中什麼都沒買。

測試用 `python -m pytest` 跑，一共 12 個。測的不只是順利的情況：價格缺失、數據過期、檢查員拒絕、同一筆交易發兩次，都測了。

`web/index.html` 是一個靜態網頁。瀏覽器打開就能看，是同一個交易臺的網頁版樣子（英文）。

## 代碼文件，一份一份說清

| 文件 | 幹什麼的 |
| --- | --- |
| `paper_desk/ingest.py` | 讀報價。字段缺了的報價直接拒掉。 |
| `paper_desk/proposals.py` | 兩個示例策略。一個提議，一個放棄。 |
| `paper_desk/arms.py` | 檢查員 A 和檢查員 B。 |
| `paper_desk/risk.py` | 寫賬本前的最後一道閘。任何一項不過，結論就是不開。 |
| `paper_desk/writer.py` | 寫批准的交易。同一筆交易想寫第二次，會被拒。 |
| `paper_desk/ledger.py` | 模擬賬本。發生過的事全記著，連理由一起記。 |
| `paper_desk/accounting.py` | 算模擬盈虧。沒有後來的報價，就留著不標價。 |
| `paper_desk/flow_data.py` | 讀編造的樣本文件。會先確認文件確實標了"合成數據"。 |
| `paper_desk/demo.py` | 把上面的演示跑起來，打印報告。 |
| `sample/synthetic_flow.json` | 演示和測試用的編造報價。 |
| `tests/test_pipeline.py` | 12 個測試。 |

## 安全規矩

- **只模擬。** 這裡的每筆交易都是模擬的。代碼沒有任何辦法夠得著券商。
- **拿不準就停。** 數據缺了、過期了、或者有一項檢查沒過，就什麼都不記。
- **不編價格。** 報價裡沒有價格，就空著，絕不編一個。
- **只寫一次。** 同一筆交易進不了兩次賬本。

## 和真系統的對應關係

先說真系統裡一筆交易是怎麼走的（只講形狀，不講策略細節）：

行情、Gamma 敞口（GEX）熱力圖和外部信號先被採集下來，原樣存成帶時間的快照。四組 AI 判斷各自讀快照，逐項核對數據新不新鮮，過期的不許當新鮮的用。判斷結果要麼是一份帶觸發條件的計劃，要麼明確寫下「本輪不更新」。計劃被觸發後，執行環節先重新詢價，再把委託發到模擬盤，等成交回執。持倉有專門的環節盯著（止盈止損、到期處理）。每一次狀態變化都逐條記賬，不覆蓋舊記錄。第二天，賬本要和券商模擬賬戶的記錄逐筆對賬，對不上就停下來，不再開新單。當晚出日報。覆盤的結果進入策略生命週期：新策略先做紙面驗證，達標了才晉級到可以下單，跑差了就淘汰。

這個演示和它的對應關係：

| 演示裡 | 真系統裡 |
| --- | --- |
| 讀樣本文件的 ingest | 採集環節：三個來源（行情數據、券商接口、信號工具）的原始數據原樣落盤成快照 |
| 示例策略提議 | 判斷環節：四組 AI 獨立判斷，加上可下單的策略版本庫，產出條件計劃或明確不更新 |
| 檢查員 A、B 和風控閘 | 判斷裡的數據新鮮度核驗，加上執行前的多道門控（演示把它們縮成了三個小檢查） |
| writer 只寫一次 | 執行環節：重新詢價、發單、等成交回執；下單入口只有一個，不許重複下單 |
| 用後一條報價標盈虧 | 記賬環節的一部分（真系統還要在次日和券商記錄逐筆對賬） |
| （演示裡沒有） | 持倉管理、次日對賬、日報、覆盤進化、策略的驗證 / 晉級 / 淘汰 |

所以這個演示只能代表真系統的中間一小段。把它當成全貌看，會看錯。

## 故意不放進來的東西

這個倉庫是骨架，策略是玩具，數據是假的。下面這些是故意留在私下裡的：

- 真實的交易策略和它的參數；
- 任何真實行情接口；
- 任何券商連接。

## 許可證

MIT
