# 南林共建 · 校园数字孪生

南京林业大学新庄校区学生自发共建项目（非校方官方项目）。从实际建筑与公共景观出发，以实拍证据持续迭代可编辑三维校园。

- [成果展厅、认领与投稿](https://njfu-campus-cobuild.pages.dev/)
- **[下载完整 ReadyView v0.2.1（推荐，单个 ZIP，约 886 MB）](https://github.com/1linkious1/njfu-campus-digital-twin/releases/download/v0.2.1/NJFU_Community_ReadyView_v0.2.1.zip)** — 云端重开验证通过，默认轻量校园全景，完整高模保留。
- [最新版 Release 与 SHA256 / QA](https://github.com/1linkious1/njfu-campus-digital-twin/releases/tag/v0.2.1) · [真实几何预览](https://njfu-campus-cobuild.pages.dev/readyview/preview.html)
- [旧版 v0.2.0（928 MB，19卷），补丁及下载说明](https://njfu-campus-cobuild.pages.dev/download.html)
- [旧版 GitHub Release](https://github.com/1linkious1/njfu-campus-digital-twin/releases/tag/v0.2.0) — 19卷全部下载至同一文件夹，7-Zip 打开 .001 即可解压。
- [任务清单](tasks.csv)（85 项初始任务，建筑名称及位置待现场确认）
- [拍摄与建模规范](CONTRIBUTING.md)
- [提交信息模板](submission-template.json)
- [公开资源与许可](ASSETS.md)

先选择任务，实拍或建模，附上依据、版本和许可；审核通过后展示/合并。未核实部分不作为精确测绘成果。本站为学生自发技术实践，不代表学校。

地图来源：© [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)，原始地理数据遵循 ODbL；任务编号与名称源自项目的初始任务目录，尚待人工核实。

- **[ReadyView 流畅打开补丁（9KB）](https://njfu-campus-cobuild.pages.dev/readyview/NJFU_ReadyView_Patch.py)**：已下载公开工程的同学不必重新下载，见 [使用说明](public/readyview/READYVIEW_README.md)；另存交互概览，完整高模渲染仍可切换。

## 渲染复刻

- **[渲染复现规范](public/rendering/README.md)**、[一键 Blender 渲染脚本](public/rendering/NJFU_render_public.py)、[真实复刻检查报告](public/rendering/REPRO_CHECK.json)。同一公开工程可复刻雨夜和日景画面；已在 4070 实测，与原始画面极接近。

## 增量版本

- [最新 v0.2.2 CampusFast 小补丁（10.4KB）](public/patches/v0.2.2/README.md)，已有 v0.2.1 的同学可直接使用。原始完整高模渲染层不改，不重复上传总工程。
- [补丁版本索引](public/patches/index.json)，按 base → patch 顺序运行。

## 资产精修与审美验收

- [逐项审核与审美测试规范](public/quality/README.md)，[85 项任务及 10 类公用资产待审清单](public/quality/asset-review.json)。仅通过有证据、有真实前后图的审核，不虚报合格。
- [Blender 材质、UV 与几何入库检查器](public/quality/VALIDATOR_README_zh.md) · [只读脚本](public/quality/validate_blender_asset.py)：4.3.2/5.3.1 两端实测，自动提示缺失材料/UV、未打包贴图、退化面和纸盒体块；技术通过不是实拍或美术通过。
