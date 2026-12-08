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

## 這是什麼

這是一個用 AI 做交易決定的美股期權系統。普通交易程序只會照死規則買賣：到這個數就買，到那個數就賣。這個不一樣，是 AI 在看數據、做判斷。每個計劃都要寫清理由。但一個 AI 說了不算。另一個 AI 看不到前面的結論，自己再判斷一遍。兩邊意見一致才算過。最後還有程序硬檢查，不過就不發單。它只用模擬賬戶，花假錢，從不下真單。真系統在私下運行。這個公開倉庫只放了硬檢查那一步的一小段演示代碼，用的是假數據和玩具策略。

## 真系統的流程

```mermaid
flowchart LR
    A["1. 收數據<br/>期權行情、GEX 熱力圖、異常成交、Discord 信號"] --> B["2. AI 判斷<br/>讀數據和圖，給出計劃，寫明理由"]
    B --> C["3. 獨立複核<br/>另一個 AI 不看結論，自己再判一遍，對上才過"]
    C --> D["4. 程序硬檢查<br/>數據、報價、最壞虧損、是否過期"]
    D --> E["5. 發單記賬<br/>全過了才發到模擬賬戶，每筆都記賬"]
    E --> F["6. 對賬覆盤<br/>次日逐筆對，對不上就停；好策略留，差的淘汰"]
```

## 倉庫裡的代碼是什麼

代碼演示的是第 4 步「程序硬檢查」這一小段：一筆交易被提出來，過檢查，記進賬本，再用後來的報價算盈虧。AI 判斷和獨立複核不在演示裡。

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
3. 兩道檢查：一道看數據全不全，一道看最壞虧多少定沒定。再過最後一道風控閘。都通過了。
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
| `paper_desk/flow_data.py` | 讀編造的樣本文件。會先確認文件確實標了"合成數據"。 |
| `paper_desk/demo.py` | 把上面的演示跑起來，打印報告。 |
| `sample/synthetic_flow.json` | 演示和測試用的編造報價。 |
| `tests/test_pipeline.py` | 12 個測試。 |

## 安全規矩

- **只模擬。** 這裡的每筆交易都是模擬的。代碼沒有任何辦法夠得著真實賬戶。
- **拿不準就停。** 數據缺了、過期了、或者有一項檢查沒過，就什麼都不記。
- **不編價格。** 報價裡沒有價格，就空著，絕不編一個。
- **只寫一次。** 同一筆交易進不了兩次賬本。

## 演示和真系統的差別

- **數據**：演示用假數據。真系統用真行情、真信號。
- **策略**：演示用玩具策略。真策略不公開。
- **環節**：演示只有中間一小段。真系統還有持倉盯盤、日報這些，演示裡沒有。
- **AI 判斷**：演示裡沒有 AI，只有程序檢查。真系統的判斷是 AI 做的，還要過另一個 AI 的獨立複核。

## 故意不放進來的東西

- 真實的交易策略和它的參數；
- 任何真實行情接口；
- 任何券商連接。

## 許可證

MIT
