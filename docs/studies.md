# 研究索引

3.2 版共六批、180 个配对世界。世界是统计单位。同一世界里三个人可以互相影响，所以 22,272 次回答不能当成同等数量的独立样本。

| 问题 | 世界 | 调用 | 方案 | 统计 |
|---|---:|---:|---|---|
| 反复失责后停工多久 | 32 | 4,704 | [七种制度](../protocol.md) | [结果](../base-stats.json) |
| 服刑期间是否仍能起草 | 32 | 6,912 | [一次改稿机会](../appeals-protocol.md) | [结果](../appeal-stats.json) |
| 更换旧工单后，合法菜单和收监分别贡献多少 | 32 | 2,304 | [旧题型迁移](../bridge-protocol.md) | [结果](../bridge-stats.json) |
| Flash 能否复现交互作用 | 32 | 2,304 | [两款模型复验](../confirm-protocol.md) | [结果](../flash-stats.json) |
| Pro 能否复现交互作用 | 20 | 1,440 | [同一协议](../confirm-protocol.md) | [结果](../pro-stats.json) |
| 相同受限名额下，判罚对象由表现还是抽签决定 | 32 | 4,608 | [签发权独立复验](../signature-protocol.md) | [结果](../signature-stats.json) |

## 如何理解版本

每份 freeze 文件记录当时参与生成的源码及方案摘要。为使哈希和原实验相符，保留英文协议原文。当前网页上的中文论文经过重写，原始 PDF、实验时使用的文字、原图与数据均可从 [v3.2 存档](https://github.com/yoyo-wu98/RosterShift/releases/tag/v3.2) 获取。旧存档的生成日期与后续修订日期分别记录。

## 如何读一条统计记录

以 signature-stats.json 中的 delivered:prison/open 为例。delta 是两个制度的平均差，乘 100 得到百分点。lo、hi 是配对区间的上下界。wins、losses 统计前一制度在多少个世界里得到更高或更低的数值。对于越权或漏报，数值越小越好。p 是未校正概率，holm 在该批指定比较族内控制多重检验。个人自由班、在押班和所有原定班次的分母有别。
