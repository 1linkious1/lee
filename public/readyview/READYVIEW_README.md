# v0.2.0 交互初始视图补丁（保留完整模型）

这是对公开发布 NJFU_Community_Base_v0.2.blend 的本地视图优化脚本，不是另一个校园模型，不需要重新下载 928MB 原模型；已经下载且验证原始文件的同学可直接应用。推荐 Blender 5.3.1。脚本只创建新 .blend，不覆盖输入或已有输出；不会访问网络。建议先保存正在编辑的工程并关闭其它 Blender 进程。

Windows PowerShell（路径改成你的实际位置）：
```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe' -b '.\NJFU_Community_Base_v0.2.blend' --disable-autoexec --python '.\NJFU_ReadyView_Patch.py' -- --output '.\NJFU_Community_Base_v0.2_ReadyView.blend'
```
Linux/macOS (Blender 命令已经可用):
```bash
blender -b NJFU_Community_Base_v0.2.blend --disable-autoexec --python NJFU_ReadyView_Patch.py -- --output NJFU_Community_Base_v0.2_ReadyView.blend
```
也可以添加 `--preview ReadyView_actual_overview.png --detail-preview ReadyView_actual_core.png` 将真实校园概览渲染嵌入独立 Rendered Preview 工作区（如已提供图片；核心区图可在 Image Editor 图像下拉框选择）。输入必须是未应用过补丁的公开 v0.2 基础版。输出路径不存在时才写入，输出概览旁另有 QA JSON。

打开 ReadyView 文件，Layout 默认彩色实体/正交校园全景，不展示辅助相机/灯光线/网格。右上角 View Layer 下拉框：
- 01 Interactive Overview：默认流畅概览。仅此层隐藏近景微小植被细节，原位置使用共享轻量树冠代理。代理不参与正式渲染；适合浏览定位、建筑建模。
- 02 Full Detail + Render：保留原全部高模细节及原渲染属性；实际 F12 渲染只执行这层，内存占用明显更大。进入编辑哪一棵树/草前切换该层。 
- 概览不等于最终光追渲染；原相机动画、建筑、道路、材质纹理与真实雨夜渲染都保留。外部公开图片与图层效果有差别；实际GPU性能因硬件而异。

云端 Blender 5.3.1 验证：原始 5736 个对象矩阵、340 个核心网格坐标/索引 SHA、全部相机变换/动画曲线/时间轴、94 张内嵌图像不变。原视图层 194,041,317 可见实例面，交互层 10,456,843（减少 94.61%）。399 个树冠代理使用 11 份共享几何。公开原版 SHA256 (blend)：af6fad5635f0b9493b1f6d9fee1630e8432526a05fbebcce80292eea7dbea9b4。
