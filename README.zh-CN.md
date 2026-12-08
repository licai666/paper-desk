<p align="center">
  <img src="assets/logo.svg" width="72" alt="Paper Desk 标志">
</p>

<h1 align="center">Paper Desk（模拟交易台）</h1>

<p align="center"><a href="README.md">English</a> | <b>中文</b></p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white" alt="Python 3.11+">
  <img src="https://img.shields.io/badge/license-MIT-green" alt="许可证: MIT">
  <img src="https://img.shields.io/badge/tests-12%20passing-brightgreen" alt="测试: 12 个全过">
</p>

**Paper Desk 是一个美股期权的模拟交易台。它能记模拟交易，下不了真单。**

在这里，程序里的策略只能提出交易建议。建议不是订单。两个检查员都点头，建议才会被写进模拟账本，而且只写一次。后来的报价会算出这笔交易的模拟盈亏。

它不连券商，没有真实行情。演示全程离线，读的是一份编造的报价文件。

![Paper Desk 的网页版](assets/screenshot.png)

## 它是怎么运转的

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

`web/index.html` 是一个静态网页。浏览器打开就能看，是同一个交易台的网页版样子。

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

## 故意不放进来的东西

这个仓库是骨架。它展示的是一个安全交易台的形状，策略是玩具，数据是假的。下面这些是故意留在私下里的：

- 真实的交易策略和它的参数；
- 任何真实行情接口；
- 任何券商连接。

## 背景

Paper Desk 是一套更大的模拟交易系统的公开骨架。真系统在私下运行，形状和这里一样：提议、两次检查、只记一次、按报价结算。只有骨架公开，让别人能看懂这套安全设计，也能自己跑一遍。

## 许可证

MIT
