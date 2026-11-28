# NER Evaluation: Tokens vs. Entity Spans

独立编写的迷你演示。用虚构文本说明：逐词准确率很高，并不意味着模型正确识别了实体的完整边界。

## 运行

需要 Python 3，无需安装依赖或下载模型。

```sh
python3 evaluate.py
python3 -m unittest -v
```

## 例子

在 `Aster Vale presented a concept at Lantern Lab .` 中，我们人为设定两个实体：`Aster Vale` 是人名，`Lantern Lab` 是组织名。假设模型正确识别了组织，但只把 `Aster` 当成完整人名。这样有 8/9 个词的标签完全相同，但完整实体只匹配 1/2 个，精确率、召回率和 F1 都是 0.50。

跨度以左闭右开的位置表示，只有类型和两个边界都相同才计入真阳性。连续的 `I-类型` 必须接在同类型实体上，否则程序报错，而不是偷偷更改预测。这个程序用于讲解评估规则，不训练模型，也不宣称展示课程项目的实测结果。

## English summary

A standalone example of exact-match entity evaluation with strict BIO validation. It uses invented text and labels; the code, data and outputs are not from any course submission or team repository.
