# Cloudflare Pages 部署

1. 登录 Cloudflare，Workers & Pages → Create → Pages → Connect to Git。
2. 授权 GitHub 仓库 `1linkious1/njfu-campus-digital-twin`（只选该仓库），production branch: `main`。
3. Framework preset: None；build command 留空；build output directory: `public`。
4. 发布后使用项目实际 `pages.dev` 域名；大陆不同运营商可达性需实测。免费 Pages 不等同中国大陆节点，正式大陆节点与备案资格需另确认。

静态前端无需 GPT 登录，11张实际渲染与85项任务直接随站点发布，无外部图片依赖。投稿经 QQ 群或 GitHub Issues；数据和公开资源可在 GitHub 更新后触发重建。静态站不能直接存储新文件、自动记名或实时统计未归档QQ群记录，维护者需更新结构化贡献数据。
