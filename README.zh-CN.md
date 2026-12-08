<p align="center">
  <img src="assets/logo.svg" width="80" alt="Paper Desk 标志">
</p>

<h1 align="center">Paper Desk</h1>

<p align="center"><a href="README.md">English</a> | <b>中文</b></p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white" alt="Python 3.11+">
  <img src="https://img.shields.io/badge/license-MIT-green" alt="许可证：MIT">
  <img src="https://img.shields.io/badge/tests-12%20passing-brightgreen" alt="测试：12 个通过">
</p>

<p align="center"><b>一个小型的美股期权模拟交易台：策略提出交易建议，两位检查员都同意后，这笔交易才会写进模拟记录。</b></p>

Paper Desk 只做模拟盘。它不连接任何券商，也不会下真实的单。演示用的是一个小的样例文件，里面是编出来的数据，并明确标注为“合成数据”，运行时不需要联网。

## 截图

**网页**（`web/index.html`）

![Paper Desk 网页](assets/screenshot.png)

**终端里的演示**（`python -m paper_desk`）

![终端里的演示输出](assets/terminal.png)

## 它能做什么

- 从合成数据样例文件里读取期权报价。
- 让样例策略提出交易建议。建议不等于下单。
- 请两位检查员（A 和 B）分别审查每条建议，两位都说“可以”才算通过。
- 把通过的交易写进模拟记录，每笔只记一次。
- 拿这笔交易和之后的报价对比，算出模拟盈亏。

## 流程

![流程：数据进来、策略提建议、两个检查员都同意、记入模拟盘、算盈亏](assets/flow-zh.png)

```mermaid
flowchart LR
  A[1. 数据进来] --> B[2. 策略提建议]
  B --> C[3. 两个检查员都同意]
  C --> D[4. 记入模拟盘]
  D --> E[5. 算盈亏]
```

1. **数据进来。** 演示读取 `sample/synthetic_flow.json` 里的报价。缺了的报价直接跳过，不会自己补一个数。
2. **策略提建议。** 样例策略看第一条报价，可能提出一笔交易建议。
3. **两个检查员都同意。** A、B 两位检查员各自检查这条建议。只要有一位说“不行”，或者某项检查没法进行，就不记录。
4. **记入模拟盘。** 只有一个记录员负责写模拟账本，每笔通过的交易只记一次。
5. **算盈亏。** 拿这笔交易和同一期权之后的报价对比。如果没有之后的报价，这笔就标为“未定价”。

更详细的说明见 [docs/architecture.md](docs/architecture.md)（英文）。

## 目录结构

| 文件夹 / 文件 | 作用 |
| --- | --- |
| `paper_desk/` | Python 代码：读数据、提建议、检查、记录、对比 |
| `sample/` | 演示用的合成数据样例 |
| `web/` | 介绍这个交易台的简单静态网页 |
| `tests/` | 12 个测试，检查上面这些步骤 |
| `assets/` | 标志、流程图和截图 |
| `docs/` | 简短的流程说明，以及防止私有数据混进来的检查清单 |

Flow Data 是这个交易台围绕的数据来源，它是一个第三方的做市商 GEX / 异动资金流 API。本仓库不会调用它，演示只读取本地的合成数据文件。

## 怎么运行

```bash
python -m pip install -e ".[dev]"
python -m paper_desk
python -m pytest
```

运行后你会看到上面终端截图里的输出：一笔模拟成交，以及一个用之后的合成报价算出的标记价。

## 许可证

MIT，见 [LICENSE](LICENSE)。
