<a href="https://esteying.github.io/mianzhou-106/"><img src="reader/cover.jpg" width="200" align="right" alt="一尾大红鲤鱼驮着蓝白中巴跃出江面"></a>

# 人齐了就走

**已完结**　·　全 6 卷　·　178 章　·　66.6 万字（含标点）

无限流　/　群像　/　双男主　/　轻喜剧

[**打开阅读器**](https://esteying.github.io/mianzhou-106/)　·　[从第一章开始](https://esteying.github.io/mianzhou-106/#c1)　·　[第 178 章](https://esteying.github.io/mianzhou-106/#c178)

> “你出院的时候是怎么答应我的？”
>
> “我不答应你能出院吗？”

鲍驰借了姐夫的西装，去一场婚礼上扮演新娘的第八任前夫。日结八百，包吃包车。

其实他是去找人的。

四个月前，有个男人守在病床边，非逼他发誓，这辈子再也不上那辆白车。有人告诉鲍驰，那个人至今还站在车上。

这趟车，去时十个座，回来也是。至于坐的是谁，车不管。

<br clear="both">

## 分卷

| 卷次 | 卷名 | 章节 |
| --- | --- | --- |
| 卷一 | [娘家人](https://esteying.github.io/mianzhou-106/#c1) | 1 – 15 |
| 卷二 | [天黑请开麦](https://esteying.github.io/mianzhou-106/#c16) | 16 – 40 |
| 卷三 | [拎包入住](https://esteying.github.io/mianzhou-106/#c41) | 41 – 62 |
| 卷四 | [本人签收](https://esteying.github.io/mianzhou-106/#c63) | 63 – 82 |
| 卷五 | [探视时间](https://esteying.github.io/mianzhou-106/#c83) | 83 – 113 |
| 卷六 | [人齐了就走](https://esteying.github.io/mianzhou-106/#c114) | 114 – 178 |

## 阅读

手机扉页可以选「上下滚动」或「左右翻页」。阅读中点「Aa」随时切换，书签和进度保存在当前浏览器中。

* 翻页时左右滑动，或轻点左右两侧。轻点中央打开菜单，可拖动进度条、选章、切回滚动。右上角可添加书签。
* 滚动时轻点正文收起工具栏，电脑上双击段落可加书签。
* 两种方式都支持全文搜索、日夜切换、字体字号、行距和配色。键盘左右键分别翻页或翻章。

在网页目录旁点「下载」，可选择 EPUB、单文件 HTML 或 UTF-8 文本。直接下载仓库后，双击 `docs/index.html` 也能离线阅读。

## 版本

每章正文存放在 `chapters/`，卷目及收录范围见 `book.json`。阅读器与封面在 `reader/`，`main` 分支的 `docs/` 保存当前阅读版，GitHub Pages 从 `gh-pages` 分支根目录发布。

用 Python 3.10 或更高版本重新生成并核对三种格式，无需安装第三方库。

```sh
python3 tools/make.py
python3 tools/check.py
```

校验通过后，将 `dist/` 中的三个文件复制到 `docs/`，再把相同文件同步到 `gh-pages` 分支的根目录。额外的浏览器测试 `tools/qa.py` 使用 Playwright 和 Chromium。
