<p align="center">
  <img src="assets/logo.svg" width="72" alt="Paper Desk 標誌">
</p>

<h1 align="center">Paper Desk（模擬交易臺）</h1>

<p align="center"><a href="README.md">简体中文</a> | <a href="README.en.md">English</a> | <b>繁體中文</b></p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white" alt="Python 3.11+">
  <img src="https://img.shields.io/badge/license-MIT-green" alt="許可證: MIT">
  <img src="https://img.shields.io/badge/tests-12%20passing-brightgreen" alt="測試: 12 個全過">
</p>

## 這是什麼

Paper Desk 是美股期權的 **Paper-only** 模擬交易臺。行情單通道進入策略層：其中 **A 規則策略** 條件觸發開倉，**B AI 策略** 基於行情與結構自主決策；兩路經 **統一下單**（同標的衝突先到優先、唯一路徑寫入 Paper）進入 **持倉管理**；再由 **AI 滾動進化** 基於決策時點快照與結果（含未開倉），在人工確認與影子驗證後，回寫新增或調優規則策略。

正在運行的 Paper 交易臺按這條閉環運轉，建設也對照這張圖。Live 關閉，不連接真實賬戶。

本倉庫開源的是合成數據上的硬檢查與 Paper 記賬演示。真實策略、行情接入和券商接線不在這個倉庫裡。

## 系統架構

> 這是正在運行的 Paper 交易臺所遵循、並對照建設的系統架構。本倉庫開源的是其中硬檢查與 Paper 記賬的合成數據演示。

```mermaid
flowchart LR
    MD["行情數據接入"] --> SL
    subgraph SL["策略層"]
      direction TB
      A["A 規則策略<br/>條件觸發開倉"]
      B["B AI 策略<br/>基於行情與結構自主決策"]
    end
    SL --> U["統一下單<br/>同標的衝突先到優先<br/>唯一路徑寫入 Paper"]
    U --> P["持倉管理<br/>止盈止損與規則平倉"]
    P --> E["AI 滾動進化<br/>決策時點快照含未開倉<br/>人工確認·影子驗證後回寫"]
    E -.->|策略回寫 新增·調優| A
```

<p align="center">
  <img src="assets/framework.png" width="420" alt="Paper Desk 系統架構圖">
</p>

單通道行情接入策略層 → 統一下單 → 持倉管理 → AI 滾動進化；虛線為策略回寫（新增 · 調優），經人工確認與影子驗證後再生效。

## 倉庫裡的代碼是什麼

本倉庫開源的代碼是硬檢查與寫入 Paper 的演示：一筆交易被提出來，過檢查，記進賬本，再用後來的報價算盈虧。演示用合成數據和玩具策略。真實策略、行情接入和券商接線不在本倉庫。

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
2. 一個玩具策略提出交易：買入這張期權。它最多虧掉付出的 1.35。另一個策略放棄，它永遠放棄。
3. 兩道檢查：一道看數據全不全，一道看最壞虧多少定沒定。再過最後一道閘。都通過了。
4. 交易以 1.35 寫進賬本，只寫一次。
5. 第二條報價把它標成 1.10。賬面上這筆交易虧了。現實中什麼都沒買。

測試用 `python -m pytest` 跑，一共 12 個。測的不只是順利的情況：價格缺失、數據過期、檢查沒通過、同一筆交易發兩次，都測了。

`web/index.html` 是一個靜態網頁。瀏覽器打開就能看，是這個演示的網頁版樣子（英文）。

## 代碼文件，一份一份說清

| 文件 | 幹什麼的 |
| --- | --- |
| `paper_desk/ingest.py` | 讀報價。字段缺了的報價直接拒掉。 |
| `paper_desk/proposals.py` | 兩個玩具策略。一個提議，一個放棄。 |
| `paper_desk/arms.py` | 兩道檢查的代碼：一道查數據全不全，一道查最壞虧損定沒定。 |
| `paper_desk/risk.py` | 記賬前最後一道閘。任何一項不過，結論就是不開。 |
| `paper_desk/writer.py` | 把通過的交易寫進賬本。同一筆想寫第二次，會被拒。 |
| `paper_desk/ledger.py` | 賬本。發生過的事全記著，連理由一起記。 |
| `paper_desk/accounting.py` | 算模擬盈虧。沒有後來的報價，就留著不標價。 |
| `paper_desk/flow_data.py` | 讀編造的樣本文件。會先確認文件確實標了「合成數據」。 |
| `paper_desk/demo.py` | 把上面的演示跑起來，打印報告。 |
| `sample/synthetic_flow.json` | 演示和測試用的編造報價。 |
| `tests/test_pipeline.py` | 12 個測試。 |
| `assets/framework.png` | 系統架構示意圖。 |

## 安全規矩

- **只模擬。** 這裡的每筆交易都是模擬的。代碼沒有任何辦法夠得著真實賬戶。
- **拿不準就停。** 數據缺了、過期了、或者有一項檢查沒過，就什麼都不記。
- **不編價格。** 報價裡沒有價格，就空著，絕不編一個。
- **只寫一次。** 同一筆交易進不了兩次賬本。

## 本倉庫公開的範圍

- **公開代碼**：合成數據上的硬檢查與 Paper 記賬演示，策略是玩具策略。
- **運行系統**：按上面的系統架構閉環運轉。只做 Paper。Live 關閉，不連接真實賬戶。
- **不在本倉庫**：真實交易策略和參數、真現行情接入、券商接線。

## 故意不放進來的東西

- 真實的交易策略和它的參數；
- 任何真實行情接口；
- 任何券商連接。

## 許可證

MIT
