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

**Paper Desk 是一个美股期权的模拟交易台。它能记模拟交易，下不了真单。**

它是一套更大的模拟交易系统的公开骨架。那套系统在私下运行，环节比这里多（见下面「和真系统的对应关系」）。这个仓库只留下最核心的一段：策略提出交易，检查通过，才记进模拟账本。

在这里，策略只能提出建议。建议不是订单。两个检查员都点头，建议才会被写进账本，而且只写一次。后来的报价会算出这笔交易的模拟盈亏。

它不连券商，没有真实行情。演示全程离线，读的是一份编造的报价文件。

![Paper Desk 的网页版](assets/screenshot.png)

## 演示代码的流程

下面是这个演示程序自己的流程，是简化版，不是真系统的全貌：

```mermaid
flowchart LR
    A["1. 一条报价进来<br/>来自一份编造的样本文件"] --> B["2. 策略提出一笔交易<br/>这只是建议，不是订单"]
    B --> C{"3. 检查员 A<br/>数据完整吗？"}
    C -->|不完整| X["什么都不记"]
    C -->|完整| D{"4. 检查员 B<br/>最大亏损明确吗？"}
    D -->|不明确| X
    D -->|明确| E["5. 交易写进模拟账本<br/>只写一次"]
    E --> F["6. 后来的报价到了<br/>标出模拟盈亏"]
```

道理很简单：任何一个程序都不能自己说了算。每一步都能把交易拦下来。缺了价格，绝不猜一个填上。

## 跑一遍演示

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
2. 一个示例策略提出交易：买入这张期权。它最多亏掉付出的 1.35。另一个策略放弃，它永远放弃。
3. 检查员 A 确认数据完整。检查员 B 确认最大亏损是个明确的数。风控闸门放行。
4. 交易以 1.35 写进模拟账本，只写一次。
5. 第二条报价把它标成 1.10。账面上这笔交易亏了。现实中什么都没买。

测试用 `python -m pytest` 跑，一共 12 个。测的不只是顺利的情况：价格缺失、数据过期、检查员拒绝、同一笔交易发两次，都测了。

`web/index.html` 是一个静态网页。浏览器打开就能看，是同一个交易台的网页版样子（英文）。

## 代码文件，一份一份说清

| 文件 | 干什么的 |
| --- | --- |
| `paper_desk/ingest.py` | 读报价。字段缺了的报价直接拒掉。 |
| `paper_desk/proposals.py` | 两个示例策略。一个提议，一个放弃。 |
| `paper_desk/arms.py` | 检查员 A 和检查员 B。 |
| `paper_desk/risk.py` | 写账本前的最后一道闸。任何一项不过，结论就是不开。 |
| `paper_desk/writer.py` | 写批准的交易。同一笔交易想写第二次，会被拒。 |
| `paper_desk/ledger.py` | 模拟账本。发生过的事全记着，连理由一起记。 |
| `paper_desk/accounting.py` | 算模拟盈亏。没有后来的报价，就留着不标价。 |
| `paper_desk/flow_data.py` | 读编造的样本文件。会先确认文件确实标了"合成数据"。 |
| `paper_desk/demo.py` | 把上面的演示跑起来，打印报告。 |
| `sample/synthetic_flow.json` | 演示和测试用的编造报价。 |
| `tests/test_pipeline.py` | 12 个测试。 |

## 安全规矩

- **只模拟。** 这里的每笔交易都是模拟的。代码没有任何办法够得着券商。
- **拿不准就停。** 数据缺了、过期了、或者有一项检查没过，就什么都不记。
- **不编价格。** 报价里没有价格，就空着，绝不编一个。
- **只写一次。** 同一笔交易进不了两次账本。

## 和真系统的对应关系

先说真系统里一笔交易是怎么走的（只讲形状，不讲策略细节）：

行情、Gamma 敞口（GEX）热力图和外部信号先被采集下来，原样存成带时间的快照。四组 AI 判断各自读快照，逐项核对数据新不新鲜，过期的不许当新鲜的用。判断结果要么是一份带触发条件的计划，要么明确写下「本轮不更新」。计划被触发后，执行环节先重新询价，再把委托发到模拟盘，等成交回执。持仓有专门的环节盯着（止盈止损、到期处理）。每一次状态变化都逐条记账，不覆盖旧记录。第二天，账本要和券商模拟账户的记录逐笔对账，对不上就停下来，不再开新单。当晚出日报。复盘的结果进入策略生命周期：新策略先做纸面验证，达标了才晋级到可以下单，跑差了就淘汰。

这个演示和它的对应关系：

| 演示里 | 真系统里 |
| --- | --- |
| 读样本文件的 ingest | 采集环节：三个来源（行情数据、券商接口、信号工具）的原始数据原样落盘成快照 |
| 示例策略提议 | 判断环节：四组 AI 独立判断，加上可下单的策略版本库，产出条件计划或明确不更新 |
| 检查员 A、B 和风控闸 | 判断里的数据新鲜度核验，加上执行前的多道门控（演示把它们缩成了三个小检查） |
| writer 只写一次 | 执行环节：重新询价、发单、等成交回执；下单入口只有一个，不许重复下单 |
| 用后一条报价标盈亏 | 记账环节的一部分（真系统还要在次日和券商记录逐笔对账） |
| （演示里没有） | 持仓管理、次日对账、日报、复盘进化、策略的验证 / 晋级 / 淘汰 |

所以这个演示只能代表真系统的中间一小段。把它当成全貌看，会看错。

## 故意不放进来的东西

这个仓库是骨架，策略是玩具，数据是假的。下面这些是故意留在私下里的：

- 真实的交易策略和它的参数；
- 任何真实行情接口；
- 任何券商连接。

## 许可证

MIT
