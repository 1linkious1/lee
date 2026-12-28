# 南林校园 3D 渲染复现规范（v0.2.1）

本项目的渲染来自可编辑 Blender 场景，非实拍、非 AI 生图。**先下载与校验版本，再用同一个相机与预设渲染**；同一场景与相机的构图应一致，但不同显卡、驱动、降噪器不保证逐字节相同。所有未核实建筑仍应标注为待核实。

## 1. 下载和准备

- 推荐 [公开 v0.2.1 完整工程](https://github.com/1linkious1/njfu-campus-digital-twin/releases/tag/v0.2.1)，ZIP SHA256 `6812bebe533e4095088034fe2fb9993fb61f145e327701e84fd4448ebbaa70da`。解压打开 `NJFU_Community_Base_v0.2_ReadyView.blend`。旧版 v0.2.0（19卷）亦兼容；其原始 blend SHA256 为 `af6fad5635f0b9493b1f6d9fee1630e8432526a05fbebcce80292eea7dbea9b4`。
- 使用 [Blender 5.3.1 官方发行版](https://download.blender.org/release/Blender5.3/)，不要用低版本重存工程。原工程 94 张材质图（含 4K HDRI）已内嵌，ReadyView 中还含两张浏览预览。打开文件后，默认是低成本交互层；**最终渲染使用 `02 Full Detail + Render`**。不要将浏览替身参与渲染。
- RTX40 系列推荐 OptiX；其他 NVIDIA GPU 可以 CUDA。非 NVIDIA 可指定 HIP、Metal、OneAPI（需本机驱动和 Blender 支持，未逐一实测）。CPU 可用但完整高模可能较慢、吃内存。脚本不会偷偷回退 CPU。
- 下载同目录的 [NJFU_render_public.py](NJFU_render_public.py)。脚本仅修改运行中的临时场景、输出 PNG 与 JSON，不保存原 blend、不执行项目自动脚本、不联网。

## 2. 最快复刻展厅的一张图（Windows PowerShell）

把脚本放在解压到的工程文件同一个目录，开 PowerShell 进入该目录。将 Blender 路径改成你的实际位置：

```powershell
$B = "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
$F = ".\NJFU_Community_Base_v0.2_ReadyView.blend"
& $B -b $F --disable-autoexec --python-exit-code 1 --python .\NJFU_render_public.py -- --preset globe-quick --device optix --output .\renders_globe
```

Linux/macOS 若 blender 已配置 PATH：

```bash
blender -b NJFU_Community_Base_v0.2_ReadyView.blend --disable-autoexec --python-exit-code 1 --python NJFU_render_public.py -- --preset globe-quick --device auto --output renders_globe
```

输出 `globe-quick.png`（1600×900，48采样，帧100，40mm）和 `render_report_*.json`。这对应展厅的「地球仪夜景与环形道路」。先 `--dry-run` 可打印参数而不渲染。调试可加 `--width 800 --height 450 --samples 16`，最终复现时删掉覆盖参数。

## 3. 日景、夜景和机位预设

相同命令替换 `--preset` 和输出目录。默认使用表中分辨率与采样；不要手动移动相机或改材质后声称与基准复现。

| 预设 | 帧／相机 | 原始分辨率 | 采样／自适应阈值 | 说明 |
|---|---|---|---|---|
| globe-quick | 100 / RAIN 02 / 40mm | 1600×900 | 48 / .035 | 实测复刻展厅地球仪夜景 |
| night | 30、100、151、210 / 原电影相机 | 1920×1080 | 96 / .018 | 正式电影级夜景参数；可 `--frames 100 151` |
| day-globe | 100 / 拟合实拍角度 53.084mm | 1536×1024 | 56 / .025 | 地球仪日景对照 |
| day-avenue | 151 / RAIN 03 原相机 | 1600×900 | 56 / .025 | 日景樱花大道 |
| library-photo | 210 / VERIFY 原照片机位 105.099mm | 1500×1000 | 56 / .025 | 老图书馆照片机位 |
| library-center | 210 / 近地 105mm | 1080×1620 | 56 / .025 | 实测复刻展厅老馆入口 |
| library-front | 210 / 正交 73.5m | 1700×850 | 56 / .025 | 结构校对，临时隐藏部分前景植物，不代表最终景观 |
| library-roof | 210 / 43mm斜侧高机位 | 1600×1000 | 56 / .025 | 屋顶、檐口检查 |
| yifu-day | 151 / 30mm | 1600×1200 | 56 / .025 | 公开底稿逸夫楼，不含未公开独立贡献 |
| teach5-side | 151 / 18.5mm | 1600×1200 | 56 / .025 | 教五楼侧面公开底稿，不含内部试装 |

**基准摄像机时间线（24 fps / 240 帧）：**

- 1–72：西门低机位，34mm。
- 73–126：紫湖溪后地球仪环路，40mm。
- 127–184：樱花大道，35mm。
- 185–240：老图书馆广场，32mm。

**雨夜保存参数：** Cycles，AgX / Medium High Contrast，曝光 2.17，Gamma 1.0，seed 0，最大反弹 7，漫反射 2、光泽 3、透射 4、透明 12、体积 1。保留工程原有灯光、天空、雨丝、景深、积水、合成器和镜头轨迹；脚本只设置输出和采样。正式渲染默认 96 样本，OptiX 降噪。  
**日景：** 原工程打包的 `overcast_soil_puresky_4k.hdr`；Z 轴翻转，旋转 35°，按 HDRI 下半球中位亮度归一到 .55；关闭夜间实景灯、雨雾和合成，AgX Medium High Contrast，曝光 .63（day-globe／library-center 为 1.0）。这只是核对光照，不修改模型。

## 4. 完整十秒视频与续渲

```powershell
& $B -b $F --disable-autoexec --python-exit-code 1 --python .\NJFU_render_public.py -- --preset night --animation --device optix --output .\frames --resume
ffmpeg -framerate 24 -start_number 1 -i ".\frames\frame_%04d.png" -frames:v 240 -c:v libx264 -crf 18 -pix_fmt yuv420p ".\NJFU_RainNight_1080p24.mp4"
```

用 PNG 图序列而不是直接写 MP4，失败可续跑。脚本检查 PNG 文件头、尺寸和结束标记，已完成帧不覆盖；改变分辨率、采样、工程版本或相机必须新建输出文件夹，避免混用旧帧。验证完整 240 帧之后才能编码。视频默认无音频，无需外部素材。参考本机实际测速，不将单帧性能等同整段时间；不要同时开高模视口与全量渲染。

## 5. Blender GUI 手工步骤

打开副本 → 右上 View Layer 选 Full Detail + Render → Render Properties 选 Cycles，GPU Compute → Preferences > System 核对 OptiX/CUDA → 设置 Output 1920×1080、24 fps、1–240 → 时间轴跳到100或151 → F12。  
渲染静帧选 Image > Save As，PNG。日景和照片拟合机位推荐用脚本，所有定量参数都记录在 JSON 中。若只浏览，请使用轻量视图，不要打开材质预览或启动动画播放。

## 6. 已实测复现记录，如何判定成功

在 RTX 4070 Laptop 8GB、Blender 5.3.1 同一台机器，使用 v0.2.0 逐字节一致源工程生成的 ReadyView 副本，实际运行发布脚本，只读源工程：
- 夜景 `globe-quick`：1600×900，48采样，实际渲染 14.38 秒。比展厅原始未经压缩 PNG 的平均绝对 RGB 像素差约 **0.011/255**；构图、镜头和视觉一致，独立 PNG 字节哈希不同。
- 日景 `library-center`：1080×1620，56采样，实际渲染 13.64 秒。与原始日景比较平均绝对 RGB 像素差约 **0.045/255**。少量差异与公版素材清理、精度、降噪有关，不能据此声称每像素相同。
- [机器可读实测报告](REPRO_CHECK.json)。渲染前先确认版本、图层、机位、贴图；如发生渲染失败，报告实际错误而不是发空图。

展厅中还有历史阶段（PhotoMatch、TreeReality、ArchitectureReality、ArchvizDepth），那些图片来自对应旧工程；以新版重放同类相机不等同于逐像素复现历史旧模型。已公开母版相机与上述两张实测图片能够真实复刻，其他预设提供同一母版参数和机位，尚未逐个实渲。内部 Codex 增量不是公开素材。每次发布新照片请保留模型版本、相机或矩阵、帧号、分辨率、采样、HDRI/光照、渲染器、素材许可和运行报告。

## 7. 同学自己的改动如何交付复现

同机位修改前后各渲染一张，注明基准版本、具体任务编号、变化对象/集合、真实证据来源、许可与未核验信息。提交独立修改文件与 `render_report_*.json`，不要覆盖总工程。更多见 [共建规范](https://github.com/1linkious1/njfu-campus-digital-twin/blob/main/CONTRIBUTING.md) 与 [任务目录](https://njfu-campus-cobuild.pages.dev/task)。学校名称仅用于学生自发艺术重建，不代表学校官方或测绘成果。
