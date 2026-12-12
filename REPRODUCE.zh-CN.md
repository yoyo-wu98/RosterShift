# 离线复核 RosterShift 4.0

## 先选要核对的内容

| 手里的材料 | 可以验证什么 | 命令 |
|---|---|---|
| Git 工作目录 | 九份本轮冻结记录、旧版哈希、故事分数、改签汇总、4,096 种需求 | `python3 -B verify.py --summary` |
| 带版本号的完整实验包 | 上述检查、文件清单、23,301 份模型记录、社会状态、改签与公开题答案 | `python3 -B verify.py` |
| 完整包加 NumPy | 上述检查、统计区间、比较族、用量、名额跨班分配 | `python3 -B verify.py --stats` |

[下载 RosterShift-4.0.zip](https://github.com/yoyo-wu98/RosterShift/releases/download/v4.0/RosterShift-4.0.zip) 与 [Archive-4.0.sha256](https://github.com/yoyo-wu98/RosterShift/releases/download/v4.0/Archive-4.0.sha256)，放在同一目录。GitHub 自动生成的 Source code 包不带完整轨迹。请在新目录解压，保留原文件名及换行符。以下命令适用于 macOS，Linux 可将 shasum 一行换成 `sha256sum -c Archive-4.0.sha256`。

```sh
shasum -a 256 -c Archive-4.0.sha256
unzip -q RosterShift-4.0.zip
cd RosterShift-4.0
python3 -B verify.py
```

使用 Python 3.10 及以上版本，保持断言开启。基础重放只用标准库，不读密钥，不访问模型。先按 manifest.sha256 检查文件，再从每次已存的请求与回答重建当班状态。末行以 `Verified 23301 archived responses` 开头。记录的内部哈希能发现数据变化，不能代替服务商签名。

## 复算统计

使用 Python 3.10 至 3.13 创建一次环境，安装依赖后可断网重放。发布前的统计复核使用 Python 3.13.5 和 NumPy 2.1.3。

```sh
python3.13 -m venv .venv
.venv/bin/python -m pip install numpy==2.1.3
.venv/bin/python -B verify.py --stats
```

核对成功时末行以 `Verified paired estimates` 开头。主统计见 [results.json](lab/results.json)，额度试验另见 [window.json](lab/window.json) 和 [capacity.json](lab/capacity.json)。不同平台的浮点运算或重抽样序列可能有差异。脚本按归档值严格比较。

## 定位一处改动

1. 打开 results.html，选择「改过方向」。记录原题号 i。网页展示的题号从零开始。
2. 查看 `lab/records/external/{i}-extract-0-0.json` 中的原始输入和 text。程序在 [adjudicate](lab/jurisdiction.py) 中核对查询对象属于初始映射的哪一列。
3. 在 [external.json](lab/external.json) 中按 i 查找同题的 written、fallback、custody 与正确性。故事编号 story 在网页上加一显示。
4. 执行 `python3 -B -m lab.audit` 核对上游标签、故事去重、选项映射和模板倒推结果。执行 `python3 -B -m lab.credits` 单独核对名额上界。

## 重建阅读材料

在完整包的副本中安装 Markdown 3.8 后运行 `python3 -B render.py`，即可从论文、图表与轨迹重建单文件网页。若要重绘图表，请安装 Matplotlib 3.10.0，将环境变量 ROSTERSHIFT_FONT 指向含中文字形的本机字体，先运行 `python3 -B -m lab.plots`。PDF 由浏览器按 A4、背景图形开启、页眉页脚关闭打印生成。字体变化可影响换行。

实验程序含显式的 `--live` 付费采样入口。离线复核不需要这个参数。新采样应在单独副本中使用新的输出位置，避免从归档目录命中旧回答。带 `--write`、`--rebuild` 的分析入口会改动相应结果文件。3.2 的 22,272 次回答独立存放，请用[旧版重放说明](docs/replay32.md)。
