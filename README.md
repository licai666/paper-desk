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

这是一个美股期权自动交易系统的公开演示。真系统在私下运行。它只用模拟账户，花的是假钱，从不下真单。它会读行情和交易信号，按策略决定开一笔单还是跳过。开单前，它先做安全检查。每一笔它都记下来，第二天再和券商的记录对一遍。这里的代码只演示其中一小段，用的是假数据和玩具策略。

## 真系统的流程

```mermaid
flowchart LR
    A["1. 收数据<br/>期权行情、GEX 热力图、异常成交、Discord 转发的信号"] --> B["2. 按策略判断<br/>开一笔模拟单，或跳过并写明原因"]
    B --> C["3. 安全检查<br/>查数据、查报价、查最大亏损，都过了才发单"]
    C --> D["4. 记账对账<br/>每笔都记，次日和券商对，对不上就停"]
    D --> E["5. 复盘<br/>好用的策略留下，不好用的淘汰"]
```

## 仓库里的代码是什么

代码演示的是流程中间的一小段：一笔交易被提出来，过安全检查，记进账本，再用后来的报价算盈亏。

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
3. 两道检查：一道看数据全不全，一道看最坏亏多少定没定。再过最后一道风控闸。都通过了。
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
| `paper_desk/flow_data.py` | 读编造的样本文件。会先确认文件确实标了"合成数据"。 |
| `paper_desk/demo.py` | 把上面的演示跑起来，打印报告。 |
| `sample/synthetic_flow.json` | 演示和测试用的编造报价。 |
| `tests/test_pipeline.py` | 12 个测试。 |

## 安全规矩

- **只模拟。** 这里的每笔交易都是模拟的。代码没有任何办法够得着真实账户。
- **拿不准就停。** 数据缺了、过期了、或者有一项检查没过，就什么都不记。
- **不编价格。** 报价里没有价格，就空着，绝不编一个。
- **只写一次。** 同一笔交易进不了两次账本。

## 演示和真系统的差别

- **数据**：演示用假数据。真系统用真行情、真信号。
- **策略**：演示用玩具策略。真策略不公开。
- **环节**：演示只有中间一小段。真系统还有持仓盯盘、日报这些，演示里没有。

## 故意不放进来的东西

- 真实的交易策略和它的参数；
- 任何真实行情接口；
- 任何券商连接。

## 许可证

MIT
