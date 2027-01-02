# 审美与最终发布门禁（只读）
 
这是自愿运行的**最终发布前置核对**，不修改任何模型或审核状态，不阻止同学在草稿中使用待修白模作为定位参考。不能把白模、未知位置或暂未通过的候选冒充真实完成的楼栋。使用已发布的 `validate_blender_asset.py` 先真实检查几何、材质、UV；此脚本再读取公开的 `asset-review.json`，核对是否存在任何未完成条目。技术检查零错误不等于审美或现场准确性。
 
```bash
python public/quality/check_release_readiness.py public/quality/asset-review.json --mode final --json-out release_report.json
```
- 默认检查整个登记范围，包括建筑及跨资产项。`--scope-file subset.json` 指定某次局部发布实际包含的精确任务 ID 列表；局部通过不能称为全校通过。
- `--mode draft` 只报告，不阻止迭代。最终模式任何未验项目均返回 2；数据或范围错误返回 3；登记范围均满足才返回 0。
- 单项最终要求：六项检查+单项状态均为 pass、两名不同项目评审的带证据批准、真实技术报告记录零错误和模型 SHA256、实际渲染与实照及本范围的审查记录。示例字段如下，仅是格式示例，不是真实批准：
```json
{
  "review_approvals": [
    {"reviewer_id":"public-pseudonym-A","decision":"approve","evidence_ref":"review-report-A"},
    {"reviewer_id":"public-pseudonym-B","decision":"approve","evidence_ref":"review-report-B"}
  ],
  "technical_validation":{"result":"pass","error_count":0,"model_sha256":"<实际64位十六进制模型SHA256>","report_ref":"actual-technical-report"},
  "render_evidence":{"actual_render_ref":"actual-blender-render","source_reference":"source-photo-or-permitted-link","same_scope_review_ref":"independent-comparison"}
}
```
审核者可使用项目唯一公开昵称/ID，不公开学号、邮件等私人信息。脚本不能独立判断两个人是否确实不同、链接是否真实、视觉质量、实地位置、真实性或文件实际内容；维护者应核对真实审核报告、模型SHA和实际对应场景，不能通过编造字段获得通过。脚本只核对登记数据，不自动决定上传、修改边界或合入总工程。
 
实测本次登记的95项（85任务+10跨资产项）最终模式0项可正式发布、95项仍待审核，退出2；草稿模式退出0。六个最小自动测试全部通过，包括白模未审、重复审核人、缺实际渲染、技术失败、未知范围和虚构的全通过测试夹具。测试夹具不是校园真实审批。

**覆盖范围提醒（2027-01-02）：** 另有 [新发现区域与缺失轮廓任务候选](extension-task-proposals-20270102.json) 25项（22个校属或组内候选闭环、3个待补绘位置/群组任务），未加入原登记表，也未自动认定产权或扩大校界。即使旧95项未来全通过，也不得据此宣称扩展后的全校范围已经完成；确认相应任务及真实归属后，纳入正式审核登记再检查最终发布。
