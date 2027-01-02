# 南林共建 Blender 资产技术入库检查器 v1.1.0
**用途：**在新候选交付、打补丁/合并前，自动挡住渲染中无面材质、证明依赖UV却缺UV、真实退化UV、贴图丢失/不便携及闭合几何技术错误。检查器默认只读原模型，仅输出JSON到终端；指定 `--json-out` 才写出明确的独立JSON报告。它不修复、不合并、不渲染、不保存或覆盖任何 .blend。

**重要：技术没有发现问题 ≠ 实景与审美通过。** 不核定照片匹配、地理位置、结构比例、颜色物理真实性、纹理有效尺度、天气、窗洞、接地、视角美感或两人审查。候选必须继续独立实拍对照与日光渲染。

## 运行（Blender 4.x / 5.x Python接口）
实际测试环境 Blender **4.3.2** Linux 与 **5.3.1** Windows。采用兼容4.x/5.x的节点类型与UV新旧接口回退；并非所有版本和渲染修改器都已验证。

命令行建议把 `--disable-autoexec` 放在打开模型之前，避免加载投稿文件时自动执行嵌入脚本。

Windows PowerShell，在解压目录执行：
```powershell
& "C:\Program Files\Blender Foundation\Blender 4.3\blender.exe" --disable-autoexec -b ".\fixture_good.blend" -t 1 --python-exit-code 20 --python ".\validate_blender_asset.py" -- --json-out ".\good_report.json" --fail-on-error --vertex-manifold-check
```
把Blender路径换成实际安装位置，把 `fixture_good.blend` 换成候选模型。

Linux:
```bash
blender --disable-autoexec -b fixture_good.blend -t 1 --python-exit-code 20 --python validate_blender_asset.py -- --json-out good_report.json --fail-on-error --vertex-manifold-check
```
无需保存文件时，省略自定义参数:
```bash
blender --disable-autoexec -b candidate.blend -t 1 --python validate_blender_asset.py
```
报告截取于 `BLENDER_ASSET_VALIDATION_JSON_BEGIN/END`。只读的 Blender 过程会退出。

### 参数与入库门槛
- `--json-out`：写出独立JSON，只接受 .json 路径，不接受输入模型路径。
- `--fail-on-error`: 硬错误完成报告后抛异常；必须配合 Blender `--python-exit-code 20` 才能给脚本/CI非零退出。默认仅报告，不主动失败。
- `--vertex-manifold-check`：额外BMesh检查声称闭合或边全闭合网格的非流形顶点；耗费额外内存。大校园先按真正独立建筑/资产验证。
- `--allow-external`：存在的外部贴图从ERROR降为REVIEW；丢失仍ERROR。默认投稿包应可携带贴图。
- `--scene NAME`：只检查指定场景；默认逐场景检查。
- `--low-face-threshold 16` 与 `--mass-dimension 2.0`：低面大体块提示阈值；并结合闭合体积与表面积的有效厚度，避免大倾斜薄板误报。薄板不是白模。
- `--uv-area-epsilon`（默认1e-12 UV面积）、`--face-area-epsilon`（默认1e-12 局部网格面积）可调，不代表实际测绘容差。

### 技术结果
| 级别 | 行为 |
| --- | --- |
| ERROR | 阻断入库。实际渲染可见网格的面缺材质/坏材质输出/已证使用UV却没有该层、UV面零面积或非有限、贴图丢失或不便携、退化或非有限几何、明确应闭合却有开放边/非流形等。 |
| REVIEW | 必须人工复核。未知映射节点、组跨上下文、颜色空间角色疑点、可能有意开放的片面、原始网格与渲染修改器差异、低面大体块等。不要将REVIEW当成错误自动补材质。 |
| INFO | 证据或未能确定的角色。仅在没有ERROR/REVIEW时返回TECHNICAL_CHECKS_NO_FINDINGS；任何输出都始终包含 `aesthetic_or_site_accuracy: NOT_EVALUATED`。 |

### 为什么不误判玻璃/金属
有效纯Principled BSDF不需要贴图，透射玻璃、金属、程序材质均可有效；UV检测只针对可证明依赖指定UV的图片采样，而非要求全场景每个对象必备UV。Generated/Object/Geometry显式接线不强制UV。没连到有效材质输出的废弃图片节点不算投产材质。低面白色哑光提示只在低面闭合大体块上触发，始终是REVIEW不是“缺材质”。

### 作者提交的闭合声明
对于有实体厚度、应闭合的墙、玻璃体、石板、柱、边条等，在对象或Mesh数据块添加自定义属性：
- `expected_closed = true`（或者1）：边界/多面共享边为ERROR；额外顶点检查开启时，非流形顶点也是ERROR。
- `allow_open = true`：明确允许薄片、幕布/有意开放的表面。不要同时声明两种相反属性。
未声明时开放边和多面共享边只REVIEW；零面积面仍ERROR。该方法避免把单面有效玻璃、叶片、窗帘、边界平面误当成破损实体。

### 检查实现边界
- 检查所有启用渲染的Scene/View Layer和未exclude/未hide_render的集合；如果对象有多条集合路径，一条可渲染则检查。hide_viewport/hide_set不是渲染隐藏。非网格对象实例、集合实例、Geometry Nodes等不能自动展开，显式提示。
- 只读原始带材质绑定的网格，非修改器求值结果；节点生成、布尔、阵列、镜像、重网格等输出需另行验证。View Layer材质覆盖也单列。
- 沿活动材质输出追踪图片节点；Image Texture未连Vector按Blender默认活动渲染UV理解；明确UVMap使用指定UV层。Mapping/Reroute/VectorMath/常见转换节点沿链追踪。自定义Attribute/跨组输入/未知节点单列IMAGE_MAPPING_UNRESOLVED，不猜测。仅检查被选中的组输出，不把内部未用输出的图片当成活跃素材。
- UV在使用该材质的面上检查3点以上采样、零面积或NaN；超出0..1只记录，不误判UDIM/平铺；不做岛重叠、切缝、Texel密度或真实贴图尺度认定。
- 贴图只查内嵌和外部路径是否存在，不读取外部文件内容；UDIM按可见打包瓦片数检查，序列/电影需人工核对。数据通道（粗糙度、法线、金属度等）期望Non-Color/Raw，色彩图误设Non-Color为REVIEW；Alpha输出不受RGB色彩空间误报。混色/数据角色、未知角色单列。EXR/HDR中的线性色彩不是错误。
- 面面积、边的面邻接、非有限坐标/奇异物体变换等检查基于原始网格。检测低面大体块时使用2×体积/表面积作为提示过滤薄板，并非建筑实际尺寸。
- 不尝试重构真实建筑，不判断室内外相符；不替代两人审美验收、实拍参照、渲染区域检查和位置核验。

## 两个可复现最小fixture
`fixture_good.blend`：5个有效渲染网格，包括正确UV/正常色彩空间的纹理墙、纯透明玻璃/金属、Generated图像坐标、45°烘焙薄金属板；3个hidden/excluded故障对象应不检查，另有断开的废弃Image Texture节点。薄金属板世界AABB约11.35×3×11.35m，真实有效厚度约0.049m，抑制假“纸盒”提示。
`fixture_bad.blend`：20个可渲染网格，混有无材质方盒、链中缺UV、塌缩UV、缺命名UV、外部/丢失贴图、色彩空间误用、未知/常量/组映射、闭合声明错误的开口面及共享边/共享顶点非流形、退化三角面、坏输出、未赋值活跃图片、有效玻璃与金属控制。组输出未连接的坏图像节点不应报错。

实际 Blender4.3.2 以1线程和 `--vertex-manifold-check` 运行:
| fixture或模型 | 数量 | ERROR / REVIEW / INFO | CI退出值 |
| --- | ---:| --- | ---:|
| fixture_good | 5（另排除3） | 0 / 0 / 0 | 0 |
| fixture_bad | 20 | 14 / 11 / 1 | 20 |
| fixture_bad --allow-external | 20 | 13 / 12 / 1 | 20 |
| 教4 R6 独立候选 | 88 | 0 / 0 / 0 | 0 |
| 文科楼 R2 独立候选 | 14（含审查背景） | 0 / 0 / 0 | 0 |
| 羽毛球馆 R3 独立候选 | 6 | 0 / 0 / 0 | 0 |

上述原始输入模型 SHA256 在检查前后完全一致；三个独立候选从其已经保存的私有交付包恢复后核验（未公开、未改总工程）。其中材料/UV技术门槛通过绝不表示建筑实景或审美通过。报告有独立对象级、材质级和问题码。执行 `python verify_reports.py` 检查报告中的预期命中和误报控制；`make_fixtures.py` 仅为创建合成fixture的开发文件，不要在源工程目录运行（会生成fixture文件）。三个已知候选模型未重复打包，只有技术报告和SHA证据。


## Windows 5.3.1 二次验证（2027-01-02）

| 输入样件 | ERROR / REVIEW / INFO | 退出码 |
| --- | --- | ---: |
| 合格合成场景 | 0 / 0 / 0 | 0 |
| 故障合成场景 | 14 / 11 / 1 | 20 |
| 教学主楼 R6 | 23 / 1 / 0 | 20 |
| 教学主楼 R7 | 0 / 1 / 0 | 0 |

R6 的23项 UV 层缺失全部被准确阻断；R7 修复后无硬错误，仍有有意开放的审查用地面提示。上述独立候选和截图没有作为完整校园模型公开。合成测试文件另行随开发包提供，公开脚本可直接检验任何投稿候选。技术结果不可替代两人独立审美与实拍对照，严禁用测试通过冒充全楼真实。