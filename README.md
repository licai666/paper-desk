<p align="center">
  <img src="assets/logo.svg" width="72" alt="Paper Desk 标志">
</p>

<h1 align="center">Paper Desk（模拟交易台）</h1>

<p align="center"><b>简体中文</b> | <a href="README.en.md">English</a> | <a href="README.zh-Hant.md">繁體中文</a></p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white" alt="Python 3.11+">
  <img src="https://img.shields.io/badge/license-MIT-green" alt="许可证: MIT">
  <img src="https://img.shields.io/badge/tests-12%20passing-brightgreen" alt="测试: 12 个全过">
</p>

## 这是什么

Paper Desk 是美股期权的 **Paper-only** 模拟交易台。行情单通道进入策略层：其中 **A 规则策略** 条件触发开仓，**B AI 策略** 基于行情与结构自主决策；两路经 **统一下单**（同标的冲突先到优先、唯一路径写入 Paper）进入 **持仓管理**；再由 **AI 滚动进化** 基于决策时点快照与结果（含未开仓），在人工确认与影子验证后，回写新增或调优规则策略。

正在运行的 Paper 交易台按这条闭环运转，建设也对照这张图。Live 关闭，不连接真实账户。

本仓库开源的是合成数据上的硬检查与 Paper 记账演示。真实策略、行情接入和券商接线不在这个仓库里。

## 系统架构

> 这是正在运行的 Paper 交易台所遵循、并对照建设的系统架构。本仓库开源的是其中硬检查与 Paper 记账的合成数据演示。

```mermaid
flowchart LR
    MD["行情数据接入"] --> SL
    subgraph SL["策略层"]
      direction TB
      A["A 规则策略<br/>条件触发开仓"]
      B["B AI 策略<br/>基于行情与结构自主决策"]
    end
    SL --> U["统一下单<br/>同标的冲突先到优先<br/>唯一路径写入 Paper"]
    U --> P["持仓管理<br/>止盈止损与规则平仓"]
    P --> E["AI 滚动进化<br/>决策时点快照含未开仓<br/>人工确认·影子验证后回写"]
    E -.->|策略回写 新增·调优| A
```

<p align="center">
  <img src="assets/framework.png" width="420" alt="Paper Desk 系统架构图">
</p>

单通道行情接入策略层 → 统一下单 → 持仓管理 → AI 滚动进化；虚线为策略回写（新增 · 调优），经人工确认与影子验证后再生效。

## 仓库里的代码是什么

本仓库开源的代码是硬检查与写入 Paper 的演示：一笔交易被提出来，过检查，记进账本，再用后来的报价算盈亏。演示用合成数据和玩具策略。真实策略、行情接入和券商接线不在本仓库。

需要 Python 3.11 或更新版本。不用安装任何第三方包。

```bash
git clone https://github.com/licai666/paper-desk.git
cd paper-desk
python -m paper_desk
```

屏幕上会打印这些：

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

刚才发生了什么，大白话版：

1. 样本文件里有两条编造的报价，都是同一张假看涨期权。第一条：买价 1.20，卖价 1.35。十五分钟后：买价 1.10，卖价 1.25。
2. 一个玩具策略提出交易：买入这张期权。它最多亏掉付出的 1.35。另一个策略放弃，它永远放弃。
3. 两道检查：一道看数据全不全，一道看最坏亏多少定没定。再过最后一道闸。都通过了。
4. 交易以 1.35 写进账本，只写一次。
5. 第二条报价把它标成 1.10。账面上这笔交易亏了。现实中什么都没买。

测试用 `python -m pytest` 跑，一共 12 个。测的不只是顺利的情况：价格缺失、数据过期、检查没通过、同一笔交易发两次，都测了。

`web/index.html` 是一个静态网页。浏览器打开就能看，是这个演示的网页版样子（英文）。

## 代码文件，一份一份说清

| 文件 | 干什么的 |
| --- | --- |
| `paper_desk/ingest.py` | 读报价。字段缺了的报价直接拒掉。 |
| `paper_desk/proposals.py` | 两个玩具策略。一个提议，一个放弃。 |
| `paper_desk/arms.py` | 两道检查的代码：一道查数据全不全，一道查最坏亏损定没定。 |
| `paper_desk/risk.py` | 记账前最后一道闸。任何一项不过，结论就是不开。 |
| `paper_desk/writer.py` | 把通过的交易写进账本。同一笔想写第二次，会被拒。 |
| `paper_desk/ledger.py` | 账本。发生过的事全记着，连理由一起记。 |
| `paper_desk/accounting.py` | 算模拟盈亏。没有后来的报价，就留着不标价。 |
| `paper_desk/flow_data.py` | 读编造的样本文件。会先确认文件确实标了「合成数据」。 |
| `paper_desk/demo.py` | 把上面的演示跑起来，打印报告。 |
| `sample/synthetic_flow.json` | 演示和测试用的编造报价。 |
| `tests/test_pipeline.py` | 12 个测试。 |
| `assets/framework.png` | 系统架构示意图。 |

## 安全规矩

- **只模拟。** 这里的每笔交易都是模拟的。代码没有任何办法够得着真实账户。
- **拿不准就停。** 数据缺了、过期了、或者有一项检查没过，就什么都不记。
- **不编价格。** 报价里没有价格，就空着，绝不编一个。
- **只写一次。** 同一笔交易进不了两次账本。

## 本仓库公开的范围

- **公开代码**：合成数据上的硬检查与 Paper 记账演示，策略是玩具策略。
- **运行系统**：按上面的系统架构闭环运转。只做 Paper。Live 关闭，不连接真实账户。
- **不在本仓库**：真实交易策略和参数、真实行情接入、券商接线。

## 故意不放进来的东西

- 真实的交易策略和它的参数；
- 任何真实行情接口；
- 任何券商连接。

## 许可证

MIT
