# Scan page audit

[English](README.md) · 简体中文 · [Deutsch](README.de.md)

我用一个 CSV 为每一页印刷页面选一张图片。这个审核工具会根据已知的页数和正放时的图片尺寸检查我的选择。它还可以按阅读顺序写出编号的 PNG 和一张缩略图总览（contact sheet）。

这些命令我是在 macOS 上从仓库根目录测试的，用的是 Python 3.9.6 和 Pillow 11.3.0。示例里用的是系统解释器。要用别的解释器，我把它的路径 export 到 `PYTHON` 里。审核需要带旋转、重采样、PNG 和 JPEG 支持的 Pillow。要重新绘制示例，我需要 Pillow 10.1 或更新版本，并带 FreeType 以使用可缩放的默认字体。

## 试一下有问题的选择

```sh
"${PYTHON:-/usr/bin/python3}" audit_pages.py page-map-faults.csv --pages 4 --size 480x640 --review-dir review-faults
```

我预期退出状态为 1，并有三条发现。第二页宽 401 像素，第三页缺失，第四页用了粗糙的 JPEG 压缩。在 `review-faults/contact-sheet.jpg` 里，第三个位置是空的。第一页的标题是歪的，这一点可以看出来，尽管那一页通过了尺寸检查。

## 试一下修正后的选择

```sh
"${PYTHON:-/usr/bin/python3}" audit_pages.py page-map.csv --pages 4 --size 480x640 --review-dir review-fixed
```

我得到 `4 expected pages, 4 selected, 0 findings`，退出状态为 0。CSV 把第四页列在最前面。在 `review-fixed/page-004.png` 里，它在顺时针转 90 度后是正的。我会以全尺寸查看编号的 PNG，检查是否有缺失的标记、歪斜的页面，或者某个位置放错了页。[完整的目视检查示例](visual-review.md)和[示例文件大小](size-budget.md)。

## 检查另一组

我把映射表存成 UTF-8 CSV，表头为 `page,image,rotate_cw`。每一行有一个印刷页码、一个图片路径，以及 0、90、180 或 270 度的顺时针旋转。属于文件名的空格我会保留，含逗号的字段我会加引号。相对路径从 CSV 所在目录算起。

我用单帧的 PNG 或 JPEG 文件。`--pages` 我填原件的总页数，包括缺失的最后一页。`--size` 我填在应用图片的 EXIF 方向和 CSV 旋转之后，预期的宽度和高度（像素）。

缺页或重复页、文件被重复使用、图片无法读取或尺寸不符，我都会得到一条发现。JPEG 警告表示量化表 0 的平均值超过 60。我用这个警告决定去哪里找丢失的细节。审核无法识别页面被调换，也无法衡量清晰可读程度。

每次导出我都用一个新目录。一张缩略图总览最多容纳 896 页。我可以省略 `--review-dir`，在不写文件的情况下再跑一次检查。状态 1 表示从可读的映射表报告了发现。状态 2 表示命令无法完成，比如映射表无法读取，或者输出目录已经存在。

## 运行测试并重新绘制示例

```sh
tests/run.sh
```

我在离线状态下用 POSIX shell 和一个可写的临时目录运行测试。CSV 和命令行测试只用标准库。当安装的 Python 缺少审核所需的 Pillow 支持时，测试运行器会报告跳过了多少个图片测试。

台灯说明页、示意图和笔迹都是我在附带的脚本里画的。要重新生成全部七个候选图片，我给它一个新目录。

```sh
"${PYTHON:-/usr/bin/python3}" draw_samples.py review-drawings
```
