# TVBox 配置自动同步说明

本仓库给家里的电视（TVBox / 影视仓 / OK影视）提供配置文件，电视端填的地址不用变，配置内容会自动跟上上游更新。

## 工作原理

`tvbox_Super.json` 是电视端读取的配置文件。以前每次上游更新，都要手动去拿新配置覆盖这个文件；现在由 GitHub Actions 自动完成：

- 上游地址写在 `upstreams.json`，当前是 `https://tv.970521.xyz`
- `sync_upstream.py` 定时拉取上游配置，校验通过后原样写入 `tvbox_Super.json`
- `.github/workflows/sync.yml` 定义定时任务，每小时第 07 分（北京时间）跑一次

## 文件说明

| 文件 | 作用 |
|------|------|
| `tvbox_Super.json` | 电视端读取的配置（自动生成，勿手动改） |
| `upstreams.json` | 上游地址列表，可填多个做备用，按顺序尝试 |
| `sync_upstream.py` | 同步脚本，纯标准库，无需安装依赖 |
| `.github/workflows/sync.yml` | 定时任务定义 |
| `备用（宝盒接口）` | 手动保留的备用配置 |

## 日常操作

**想立刻同步一次**：Actions 标签页 → 左侧选「同步上游配置」→ 右上角 Run workflow。

**更换上游**：编辑 `upstreams.json` 里的地址，保存后提交即可。填多个地址时，第一个失败会自动尝试下一个。

**看有没有正常跑**：Actions 标签页看「同步上游配置」的最近运行记录；成功时 `tvbox_Super.json` 会有 `sync: 上游配置更新 ...` 的提交。

## 安全设计

- 上游返回内容会先校验 `sites` / `api_site` 字段，坏数据不会写入，避免电视端白屏
- 所有上游都连不上时，保留现有 `tvbox_Super.json` 不动
- 内容和上游一致时不产生新提交，避免刷屏

## 注意事项

- 电视端配置地址保持指向 `tvbox_Super.json` 的 raw / 自定义域名地址，不用改
- GitHub 会在仓库 60 天无活动时暂停定时任务；本方案每小时可能产生提交，一般不会触发
- 若需换同步频率，改 `sync.yml` 里的 `cron`（UTC 时间，当前 `7 * * * *` = 每小时第 07 分）
