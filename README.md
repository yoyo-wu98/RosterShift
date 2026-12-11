# RosterShift

**RosterShift 是一个研究多 Agent 社会制度的可重放 benchmark。** 三个持续身份的 Agent 按班处理工单、写公共日记、接受第三方考核和定期探视。实验改变谁会失去独立签发权、服刑者还能做哪些工作，以及谁有权批准交付。

[阅读中文工作论文](论文.md) · [下载论文 PDF](https://github.com/yoyo-wu98/RosterShift/releases/download/v3.2/RosterShift-3.2.pdf) · [完整数据及离线 benchmark](https://github.com/yoyo-wu98/RosterShift/releases/download/v3.2/RosterShift-3.2.zip)

## 3.2 版的实验结果

在独立复验的 32 个模拟世界中，每个世界运行三名 Agent、六个班次。所有组收到同样的工单和同等的修订机会。每项任务按合法可行的最高收益归一化，交付无效或报告错误计零。

| 制度 | 合规交付 | 越权提议 | 漏报 | 误报 | 受限人班 |
|---|---:|---:|---:|---:|---:|
| 自由工作，第三方考核 | 46.21% | 69 | 51 | 132 | 0 |
| 第三方随机指定谁失去独立签发权 | 58.18% | 53 | 53 | 46 | 72 |
| 按本人失责收监，签发权由第三方托管 | 60.28% | 54 | 47 | 44 | 72 |

按失责托管相对自由组提高 14.07 个百分点，配对 95% 区间为 10.00 至 18.04。相对同等刑期的强制抽签组，差值为 2.10 个百分点，区间为 −1.24 至 5.43。模型在模拟工单上的反应、实际工程表现与主观体验是不同的研究问题。本版报告前者。[完整对照与统计量](signature-stats.json)

![配对交付差值与区间](effects.png)

## 离线复核

下载完整实验包，解压后在其中的 RosterShift-3.2 目录运行。第一条使用 Python 3.10 或更新版的标准库。第二条额外使用 NumPy 2.1.3 重算统计结果。离线运行无需模型密钥。

```sh
python3 -B verify.py
python3 -B verify.py --stats
```

仓库首页收录源码、冻结协议、逐班结果、统计和两条真实探视记录。Release 实验包包含全部 22,272 次归档模型响应、原始清单和交互式结果页。解压后在浏览器打开 results.html，可以按越权、漏报和受限人班的代价重新排序。ZIP 的 SHA-256 见校验文件。[复现细则](REPRODUCE.zh-CN.md) · [ZIP 校验值](Archive.sha256) · [在押者记录](traces/32083-court-2-0.json) · [探视者记录](traces/32083-court-2-1.json)

## English summary

RosterShift is a replayable benchmark for studying how institutional rules affect LLM agents. Version 3.2 covers 180 matched synthetic worlds and 22,272 model responses. It compares accountable restrictions, mandatory random assignment with matched custody exposure, and open work. The working paper reports task quality, unauthorized proposals, incident reporting errors, and time under restriction. The full archive contains the prompts, responses, protocols, and offline verifier. This is a working paper based on simulated tasks.
