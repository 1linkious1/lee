# 南林校园共建协作指南（供 AI 与同学使用）

本仓库是南京林业大学新庄校区学生自发的数字孪生艺术重建。所有任务默认未完成或待实拍核实，不把近似艺术成果称为精确测绘。

## 读任务
- 先读 [全部任务索引](public/tasks/index.json) 或 https://njfu-campus-cobuild.pages.dev/tasks/index.json
- 独立任务规格：`public/tasks/<TASK_ID>.json`（公开 URL /tasks/<TASK_ID>.json）。选一个任务，不擅自扩大范围。
- 任务坐标基准 v0.2.0（保留旧任务 ID 和坐标）；新同学推荐完整工程 v0.2.1，已有该版可选用 v0.2.2 小补丁。Blender 5.3.1。下载见 https://njfu-campus-cobuild.pages.dev/download.html；补丁顺序以版本索引为准。提交时记录实际打开的 .blend SHA256 和已应用的补丁顺序、哈希。
- [版本与补丁索引](public/patches/index.json) · [逐资产审查与待核实项](public/quality/asset-review.json) · [渲染复现规范](public/rendering/README.md)。候选或技术复验通过不等于审美通过或已合并。
- 使用 [差分模板](public/delta_manifest_template.json)。仅在副本制作，不覆盖工程；对齐原世界坐标，1单位=1米，X东/Y北/Z上。

## 验收
必须先核对用户提供的真实照片和授权，未经验证明确标记；不要用AI生成场景冒充实拍。实景采集注意公共区域和隐私。着重比例、实际窗洞、立面凹凸、檐口、地面与植物形态、合理材质和不均匀磨损。资产必须可安全打开，打印运行检查结果；不能假称已执行或实测。

## 提交
只提交独立模型/改动集合（BLEND或GLB/ZIP，贴图打包）。原对象名、操作 add/replace/request_remove、变化清单、同机位前后截图、素材作者/来源/许可、未知点、运行状态和公开昵称。小改动无需重新提交完整工程。经两名独立审核者和维护者检查后合入，严禁自动执行未审上传文件。QQ群 1135618616；GitHub Issues/PR；提交链接 https://njfu-campus-cobuild.pages.dev/#submit 。
