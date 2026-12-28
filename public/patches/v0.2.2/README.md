# v0.2.2 小补丁 · 校园专用极速浏览层

**只下载 10.4 KB 的 Python 补丁，不用重复下载总工程。** 输入公开 v0.2.1 ReadyView（或先对 v0.2.0 应用 ReadyView 补丁）。关闭其它重型 Blender 窗口，在 Blender 5.3.1 后台运行：

```powershell
$B = "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"
& $B -b ".\NJFU_Community_Base_v0.2_ReadyView.blend" --disable-autoexec --python-exit-code 1 --python ".\NJFU_CampusFast_Patch_v0.2.2.py" -- --output ".\NJFU_CampusFast_v0.2.2_Checked.blend"
```
Linux/macOS 使用 `blender -b NJFU_Community_Base_v0.2_ReadyView.blend --disable-autoexec --python-exit-code 1 --python NJFU_CampusFast_Patch_v0.2.2.py -- --output NJFU_CampusFast_v0.2.2_Checked.blend`。

输入必须是未应用本补丁的公开 ReadyView；脚本检测图层、原对象数、原面数，输出必须是新路径，不会覆盖任何已存在文件，不访问网络、不写原模型。

- 00 Campus Fast Navigation：默认全校浏览，2,078,552 可见实例面；原先 10,456,843，相比降约80.1%。只在此层隐藏校外建筑及不必要的天气动画；1562棵树合并为84个低成本浏览代理批次，修复了3个残留校外商场网格；校园出入口与连接道路仍保留。
- 01 Interactive Overview：原交互层，10,456,843 面，个别树仍可定位编辑。新增代理只用于浏览，不可当作渲染模型。
- 02 Full Detail + Render：原完整渲染层，194,041,317 可见实例面；F12 只渲染此层。原对象矩阵、原两层和96张打包图像均保留。渲染规范：[README](../../rendering/README.md)。

此补丁已在本机 Blender 5.3.1 实际从公开 ReadyView 重新生成、重开检验；视觉概览来自实际轻量几何，性能因设备和操作场景而异，未量化帧率。模型原始精细度未降低，建筑细节还会另行通过独立修改包持续升级。

脚本 SHA256：`416ef93df6050cfef4f3164b6d61ddff2cfb080d79540e5c5d78eba63df06d78`。地理边界来自 OSM way 91198730，© OpenStreetMap contributors，ODbL 1.0；本地平面坐标 X东/Y北/Z上，原点 118.8081074E, 32.0791636N。仅作为导航范围检查，不作为法定边界或测绘数据。见原工程素材许可。
