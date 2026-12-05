> **Chatgpt代充：[aishopvip.com](https://aishopvip.com)**

# YouTube NAS Daily Uploader / NAS YouTube 每日自动上传器

> A Docker-based YouTube uploader designed for a 24/7 NAS. It uploads two queued videos per day by default, supports manual upload from a web dashboard, shows progress, enforces a one-hour safety cooldown, does not automatically retry full YouTube uploads, and archives uploaded or failed videos to prevent duplicate uploads.
>
> 一个部署在 24 小时开机 NAS 上的 Docker 自动上传系统。它默认每天定时上传 2 个队列视频，也支持在网页管理界面手动上传下一个视频；带上传进度条、1 小时硬性安全冷却、失败不自动重传整条视频、成功/失败归档，防止误重复上传。

## Project Intent / 项目目标

This project was built for a specific workflow:

- The user downloaded their published Douyin/TikTok-style videos locally.
- The current videos are a Douyin short-video batch prepared for YouTube upload.
- The goal is to move those videos to YouTube gradually, safely, and automatically from a NAS.
- The NAS is expected to run 24/7.
- The system must avoid duplicate uploads and avoid uploading too aggressively.

本项目的明确需求背景：

- 用户已将自己发布到抖音的视频批量下载到本地。
- 当前视频批次已按文件名生成 YouTube 标题、简介和标签。
- 目标是把这些视频逐步、稳定、安全地搬运到 YouTube 频道。
- NAS 设备 24 小时开机，适合长期后台运行。
- 系统必须严防重复上传，也不能上传过于频繁，避免账号风险。

## Current Behavior / 当前功能

- Uploads the first item in `data/pending/metadata` by sorted filename order.
- Reads matching video files from:
  - `data/pending/videos`
- Uploads the video to YouTube using YouTube Data API v3.
- Queued videos are prepared for YouTube Shorts: vertical `1080x1920`, short duration, and `#Shorts` in the description.
- Does not upload custom thumbnails because Shorts thumbnails are not important for this workflow.
- Moves successful uploads to `data/uploaded`.
- Moves failed videos to `data/failed`.
- Writes logs to `data/logs/uploader.log`.
- Provides a web dashboard on port `18090`.
- Supports manual upload through the dashboard button.
- Supports schedule editing through the dashboard.
- Enforces a hard one-hour cooldown after every upload attempt.

当前系统行为：

- 按文件名顺序从 `data/pending/metadata` 取第一个视频元数据。
- 从以下目录读取对应视频：
  - `data/pending/videos`
- 使用 YouTube Data API v3 上传视频。
- 队列视频按 YouTube Shorts 方式准备：竖屏 `1080x1920`、短时长，并在简介里包含 `#Shorts`。
- 不上传自定义封面，因为 Shorts 场景下封面对当前工作流不重要。
- 上传成功后移动到 `data/uploaded`。
- 上传失败的视频会移动到 `data/failed`。
- 日志写入 `data/logs/uploader.log`。
- 提供网页管理界面，默认端口 `18090`。
- 支持网页按钮手动上传下一个视频。
- 支持在网页里修改定时上传时间。
- 每次上传后强制冷却 1 小时。

## Safety Rules / 安全规则

These are hard backend rules, not only frontend button states:

- Only one upload task can run at a time.
- Manual and scheduled upload share the same backend lock.
- Clicking the manual button multiple times cannot start multiple uploads.
- A video cannot be uploaded again once it has been moved out of `pending`.
- Each upload starts a safety cooldown immediately.
- After the upload finishes, the cooldown is reset to one hour from finish time.
- During cooldown, both manual and scheduled uploads are rejected.
- A failed upload is not automatically retried, because retrying a full YouTube upload can create duplicates if YouTube received the first request.
- Failed videos are moved to `data/failed` with logs for manual review.
- A shared `data/upload.lock` file prevents parallel uploads even if two containers accidentally run against the same data folder.

这些规则在后端强制执行，不只是前端按钮禁用：

- 同一时间只允许 1 个上传任务。
- 手动上传和自动定时上传共用同一把后端锁。
- 连续点击手动上传按钮不会启动多个上传。
- 视频一旦移出 `pending` 队列，就不会被再次上传。
- 上传一开始就立刻进入安全冷却。
- 上传结束后，从结束时间重新计算 1 小时冷却。
- 冷却期内，手动上传和自动定时上传都会被拒绝。
- 视频上传失败后会自动重试 1 次。
- 第二次仍失败，则移动到 `data/failed`，后续不会卡在这个失败视频上。

## YouTube Shorts Thumbnail Policy / YouTube Shorts 封面策略

The uploader intentionally does not upload custom thumbnails.

Reason:

- This workflow targets YouTube Shorts.
- Shorts thumbnails are less important than video format, title, description, and `#Shorts`.
- Skipping thumbnail upload avoids extra API calls and thumbnail-permission failures.

本上传器现在故意不上传自定义封面。

原因：

- 当前工作流面向 YouTube Shorts。
- 对 Shorts 来说，竖屏格式、标题、简介和 `#Shorts` 比自定义封面更关键。
- 跳过封面上传可以避免额外 API 调用和封面权限失败。

## Directory Layout / 目录结构

```text
youtube-nas-uploader/
  app/                       # Python backend, scheduler, uploader, web dashboard
  config/                    # OAuth credentials, not committed to Git
    client_secret.json       # Required locally/NAS, ignored by Git
    token.json               # Generated after OAuth authorization, ignored by Git
  data/                      # Runtime queue and archive, not committed to Git
    pending/
      videos/                # Pending .mp4 files
      thumbnails/            # Pending .jpg thumbnails
      metadata/              # Pending .json metadata files
    uploaded/                # Successful uploads are archived here
    failed/                  # Failed videos are archived here
    logs/uploader.log        # Upload/failure log
    state.json               # Runtime state and cooldown
    settings.json            # Schedule setting saved from dashboard
  tools/
    organize.ps1             # Local helper used to prepare the first Douyin batch
  Dockerfile
  docker-compose.yml
  requirements.txt
```

## What Should Be Committed / 哪些内容应该提交

Commit:

- `app/`
- `tools/`
- `Dockerfile`
- `docker-compose.yml`
- `requirements.txt`
- `README.md`
- `.gitignore`
- placeholder `.gitkeep` files if needed

Do not commit:

- `config/client_secret.json`
- `config/token.json`
- `data/pending/videos/*.mp4`
- generated local thumbnails, if present; these are archived locally but not uploaded to YouTube
- metadata containing real publishing queue data
- logs
- uploaded videos
- failed videos
- `state.json`
- `settings.json`

应该提交：

- `app/`
- `tools/`
- `Dockerfile`
- `docker-compose.yml`
- `requirements.txt`
- `README.md`
- `.gitignore`
- 必要的 `.gitkeep` 占位文件

不要提交：

- `config/client_secret.json`
- `config/token.json`
- `data/pending/videos/*.mp4`
- 本地生成的封面图；如果存在，只做本地归档，不上传到 YouTube
- 真实队列元数据
- 日志
- 已上传视频
- 失败视频
- `state.json`
- `settings.json`

## Google / YouTube Setup / Google 与 YouTube 配置

1. Open Google Cloud Console.
2. Enable `YouTube Data API v3`.
3. Create an OAuth client.
4. Use `Desktop app` as the OAuth client type.
5. Download the file as `client_secret.json`.
6. Place it at:

```text
config/client_secret.json
```

Then install dependencies and run OAuth once on a machine with a browser:

```bash
pip install -r requirements.txt
python tools/local_auth.py
```

Alternative Docker authorization is possible, but the local script is recommended because it can choose an available local callback port automatically.

授权前先安装依赖，然后在有浏览器的电脑上运行：

```bash
pip install -r requirements.txt
python tools/local_auth.py
```

After successful authorization, this file must exist:

```text
config/token.json
```

中文步骤：

1. 打开 Google Cloud Console。
2. 启用 `YouTube Data API v3`。
3. 创建 OAuth 客户端。
4. OAuth 客户端类型选择 `Desktop app`。
5. 下载为 `client_secret.json`。
6. 放到：

```text
config/client_secret.json
```

授权成功后必须存在：

```text
config/token.json
```

## Prepare Upload Queue / 准备上传队列

Each video requires three files with matching base names:

```text
data/pending/videos/001_example.mp4
data/pending/thumbnails/001_example.jpg
data/pending/metadata/001_example.json
```

Metadata example:

```json
{
  "id": "001_example",
  "title": "Video title",
  "description": "Video description",
  "tags": ["personal growth", "mindset"],
  "categoryId": "22",
  "privacyStatus": "public",
  "madeForKids": false,
  "video_file": "001_example.mp4",
  "thumbnail_file": "001_example.jpg"
}
```

每个视频需要三类文件，文件名前缀对应：

```text
data/pending/videos/001_example.mp4
data/pending/thumbnails/001_example.jpg
data/pending/metadata/001_example.json
```

元数据示例：

```json
{
  "id": "001_example",
  "title": "视频标题",
  "description": "视频简介",
  "tags": ["个人成长", "思维认知"],
  "categoryId": "22",
  "privacyStatus": "public",
  "madeForKids": false,
  "video_file": "001_example.mp4",
  "thumbnail_file": "001_example.jpg"
}
```

## Local Run / 本地运行

```bash
docker compose up -d --build
```

Open:

```text
http://localhost:18090
```

停止：

```bash
docker compose down
```

## FNOS / Feiniu NAS Deployment / 飞牛 NAS 部署

Recommended NAS directory:

```text
/vol1/1000/Docker/youtube-nas-uploader
```

Copy the whole project folder to that directory.

Make sure these files are present on the NAS:

```text
config/client_secret.json
config/token.json
```

Then deploy through the Feiniu Docker Compose UI:

1. Open Feiniu NAS web UI.
2. Open Docker.
3. Open Compose.
4. Create a new project.
5. Project name: `youtube-nas-daily-uploader`
6. Project path: `/vol1/1000/Docker/youtube-nas-uploader`
7. Use the existing `docker-compose.yml`.
8. Start the project.

Open dashboard:

```text
http://YOUR_NAS_IP:18090
```

中文：

推荐在飞牛 NAS 上创建目录：

```text
/vol1/1000/Docker/youtube-nas-uploader
```

把整个项目目录复制进去。

确认 NAS 上存在：

```text
config/client_secret.json
config/token.json
```

然后通过飞牛 Docker Compose 界面部署：

1. 打开飞牛 NAS 网页管理界面。
2. 打开 Docker。
3. 打开 Compose。
4. 新增项目。
5. 项目名称：`youtube-nas-daily-uploader`
6. 项目路径：`/vol1/1000/Docker/youtube-nas-uploader`
7. 使用目录里的 `docker-compose.yml`。
8. 启动项目。

管理界面：

```text
http://你的NAS_IP:18090
```

## Docker Compose / Docker 配置

Default compose file:

```yaml
services:
  youtube-uploader:
    build: .
    container_name: youtube-daily-uploader
    restart: unless-stopped
    environment:
      TZ: Asia/Shanghai
      UPLOAD_TIMES: "08:00,20:00"
      PRIVACY_STATUS: "public"
      MADE_FOR_KIDS: "false"
      AUTH_PORT: "8080"
      WEB_PORT: "18090"
    ports:
      - "18090:18090"
    volumes:
      - ./data:/data
      - ./config:/config
```

If port `18090` is occupied, change both values:

```yaml
WEB_PORT: "18100"
ports:
  - "18100:18100"
```

如果 `18090` 被占用，把两处都改掉：

```yaml
WEB_PORT: "18100"
ports:
  - "18100:18100"
```

## Dashboard / 管理界面

The dashboard shows:

- Scheduled upload time
- Manual upload button
- Upload progress
- Safety cooldown remaining time
- Ready count
- Uploaded count
- Failed count
- Next queued videos
- Recent uploaded videos
- Recent logs

管理界面显示：

- 定时上传时间
- 手动上传按钮
- 上传进度条
- 安全冷却剩余时间
- 待上传数量
- 已上传数量
- 失败数量
- 队列中的下几个视频
- 最近上传记录
- 最近日志

## Failure Handling / 失败处理

If upload fails:

1. The system logs the failed attempt.
2. The item is moved to `data/failed`.
3. The failure reason is written to:

```text
data/failed/<failed-item>/error.log
data/logs/uploader.log
```

如果上传失败：

1. 系统记录失败日志。
2. 等待一小段时间。
3. 自动重试 1 次。
4. 第二次仍失败，则移动到 `data/failed`。
5. 失败原因写入：

```text
data/failed/<失败项目>/error.log
data/logs/uploader.log
```

## Recovery / 恢复失败视频

To retry a failed video manually:

1. Open the failed item folder under `data/failed`.
2. Move the `.mp4` back to `data/pending/videos`.
3. Move the `.jpg` back to `data/pending/thumbnails`.
4. Move the `.json` back to `data/pending/metadata`.
5. Review and fix the metadata or token issue first.

手动恢复失败视频：

1. 打开 `data/failed` 下对应失败目录。
2. 把 `.mp4` 放回 `data/pending/videos`。
3. 把 `.jpg` 放回 `data/pending/thumbnails`。
4. 把 `.json` 放回 `data/pending/metadata`。
5. 先检查元数据、token 或网络问题，再重新上传。

## Tested Result / 已验证结果

Local test result:

- First video uploaded successfully.
- YouTube video ID: `8GiUQOzMkkA`
- Queue changed from `17` to `16`.
- Uploaded count changed from `0` to `1`.
- Cooldown started correctly.
- Uploaded files were archived under `data/uploaded`.
- Custom thumbnails are intentionally skipped for Shorts uploads.

本地测试结果：

- 第 1 个视频已成功上传。
- YouTube 视频 ID：`8GiUQOzMkkA`
- 队列从 `17` 变为 `16`。
- 已上传从 `0` 变为 `1`。
- 1 小时冷却正常启动。
- 已上传文件已归档到 `data/uploaded`。
- Shorts 上传会故意跳过自定义封面。

## Notes For Future AI Agents / 给未来 AI 的说明

If another AI agent continues this project, do not ask the user to repeat the project goal. The goal is:

> Maintain a NAS-deployed Docker service that safely uploads the user's existing Douyin videos to YouTube, two videos per day by default, with optional manual upload, visible progress, strict duplicate prevention, hard one-hour cooldown, no automatic full-upload retry, and durable logs.

Important constraints:

- Do not commit secrets or videos.
- Do not remove the one-hour cooldown.
- Do not allow parallel uploads.
- Do not re-upload files already archived in `data/uploaded`.
- Keep future videos Shorts-friendly: vertical or square, short duration, and include `#Shorts`.
- Do not automatically retry full YouTube uploads; move failures to `data/failed` for manual review.
- Keep the shared file lock so multiple containers cannot upload in parallel.
- Preserve Chinese metadata and filenames.
- Keep the dashboard usable by non-technical users.

如果未来其他 AI 接手，不需要再问用户项目目标。明确目标是：

> 维护一个部署在 NAS 上的 Docker 服务，把用户已有的抖音视频安全搬运到 YouTube；默认每天 2 个，也支持手动上传；要显示进度，严格防重复上传，强制 1 小时冷却，失败后不自动重传整条视频，并保留持久日志。

重要约束：

- 不要提交密钥或视频。
- 不要移除 1 小时冷却。
- 不允许并行上传。
- 已归档到 `data/uploaded` 的文件不能再上传。
- 后续新视频要保持 Shorts 友好：竖屏或方屏、短时长，并包含 `#Shorts`。
- 不要自动重试整条 YouTube 上传；失败后移动到 `data/failed`，人工确认后再处理。
- 保留共享文件锁，防止多个容器并行上传。
- 保留中文元数据和中文文件名支持。
- 管理界面要面向非技术用户。

---

<!-- jedliuai-footer -->
由 [Jed杰德](https://jedliuai.com/) 维护 · 用 AI 重构工作、生活与创作。<br />
更多我用 AI 做的工具和教程：[jedliuai.com](https://jedliuai.com/)
