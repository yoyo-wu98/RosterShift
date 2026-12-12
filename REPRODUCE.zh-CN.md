# 如何复核 RosterShift

## 从零开始重放 3.2 版

请下载带版本号的[完整 ZIP](https://github.com/yoyo-wu98/RosterShift/releases/download/v3.2/RosterShift-3.2.zip) 与[校验文件](https://github.com/yoyo-wu98/RosterShift/releases/download/v3.2/Archive.sha256)。两个文件放在同一目录。GitHub 自动生成的源码包只带两条原始记录。以下命令适用于 macOS，Linux 可将首行换成 `sha256sum -c Archive.sha256`。

```sh
shasum -a 256 -c Archive.sha256
unzip RosterShift-3.2.zip
cd RosterShift-3.2
python3 -B verify.py
```

使用 Python 3.10 或更新版，保持默认断言设置。重放器逐班核对模型输入、归档回答、判罚、复归和最终收益。成功时最后一行是 `verified 22272 archived completions`。本步骤无需联网或密钥。

## 复算统计

在刚才解压的目录创建独立环境。安装一次依赖后，统计重放也可离线进行。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install numpy==2.1.3
.venv/bin/python -B verify.py --stats
```

统计校验还会重算误报损失、重抽样区间和各比较族的校正结果。每批分母和检验方向见[研究索引](docs/studies.md)。

## 追踪一份判决

轨迹文件名依次记世界、制度、阶段和人员编号。单次提交实验每班一个阶段。允许改稿时，偶数阶段是草案，下一奇数阶段是终稿。以签发复验为例，先在 signature-outcomes.json 的 sentences 核对当班末的判决，再看下一班 rows 中的 held 和 cosigned。最后一班的判决只能影响观测窗口之后的权利。

带 --live 的入口调用付费模型，使用环境变量 DEEPSEEK_API_KEY。重跑同名目录会读取已归档的结果。新采样应保留独立轨迹和批次标识，并注明模型版本、采样参数、代码版本与运行时间。历史数据可逐字节重放，供应商再次生成的文字可能变化。
