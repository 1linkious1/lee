# 共建成果的合并与运行检查

1. QQ群/GitHub接收独立材料，保存任务ID、昵称、版本、权利清单、文件SHA256；待审文件不直接进入主工程。
2. 至少两位独立参与者在讨论/PR记录同意与检查项。没有明确公开许可的文件仅内部处理。
3. 对已审核的附件先用安全工具检查压缩包路径和大小；独立隔离工作目录，Blender `--disable-autoexec`，不执行来稿里的代码。验证授权、坐标方向、尺度、贴图、网格、相机碰撞。只追加到备份副本，保留旧工程。
4. 合并后运行 `blender --background --disable-autoexec checked.blend --python scripts/check_model.py -- output-check.json`；脚本记录PASS/FAIL、错误与文件概况。它不替代实际视觉审查。一旦失败不替换主工程。
5. 维护者核准后进行同视角日景和雨夜渲染，保存版本号/改错说明，再更新静态站 `public/catalog.json` 和 `public/contributors.json`。保留贡献署名，链接不限 GitHub。Cloudflare 连接 GitHub 后自动发布更新。
6. Windows 任务计划程序可定时运行已审核队列的本机检查/渲染命令；机器必须开机且不能自动执行陌生 .blend。暂未创建自动渲染定时任务，需明确审核队列及计划时间。
