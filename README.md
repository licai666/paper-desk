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

这是一个用 AI 做交易决定的美股期权系统。普通交易程序只会照死规则买卖：到这个数就买，到那个数就卖。这个不一样，是 AI 在看数据、做判断。每个计划都要写清理由。但一个 AI 说了不算。另一个 AI 看不到前面的结论，自己再判断一遍。两边意见一致才算过。最后还有程序硬检查，不过就不发单。它只用模拟账户，花假钱，从不下真单。真系统在私下运行。这个公开仓库只放了硬检查那一步的一小段演示代码，用的是假数据和玩具策略。

## 真系统的流程

```mermaid
flowchart LR
    A["1. 收数据<br/>期权行情、GEX 热力图、异常成交、Discord 信号"] --> B["2. AI 判断<br/>读数据和图，给出计划，写明理由"]
    B --> C["3. 独立复核<br/>另一个 AI 不看结论，自己再判一遍，对上才过"]
    C --> D["4. 程序硬检查<br/>数据、报价、最坏亏损、是否过期"]
    D --> E["5. 发单记账<br/>全过了才发到模拟账户，每笔都记账"]
    E --> F["6. 对账复盘<br/>次日逐笔对，对不上就停；好策略留，差的淘汰"]
```

## 仓库里的代码是什么

代码演示的是第 4 步「程序硬检查」这一小段：一笔交易被提出来，过检查，记进账本，再用后来的报价算盈亏。AI 判断和独立复核不在演示里。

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
- **AI 判断**：演示里没有 AI，只有程序检查。真系统的判断是 AI 做的，还要过另一个 AI 的独立复核。

## 故意不放进来的东西

- 真实的交易策略和它的参数；
- 任何真实行情接口；
- 任何券商连接。

## 许可证

MIT
