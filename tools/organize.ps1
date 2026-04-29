param(
    [string]$SourceDir = "D:\Desktop\搬运\UID3423236770000793_派星星思维破局_发布作品",
    [string]$ProjectDir = "D:\Desktop\搬运\youtube-nas-uploader"
)

$ErrorActionPreference = "Stop"

Add-Type -AssemblyName System.Drawing

$pendingDir = Join-Path $ProjectDir "data\pending"
$videosDir = Join-Path $pendingDir "videos"
$thumbsDir = Join-Path $pendingDir "thumbnails"
$metadataDir = Join-Path $pendingDir "metadata"
$configDir = Join-Path $ProjectDir "config"

New-Item -ItemType Directory -Force -Path $videosDir, $thumbsDir, $metadataDir, $configDir | Out-Null

$items = @(
    @{ title="如果你现在很迷茫，请逼自己把这4个法则看上3遍"; cover="迷茫时看这4个法则"; tags=@("个人成长","经验分享","思维认知") },
    @{ title="当一个人开始不尊重你时，记住一个沟通技巧"; cover="别人不尊重你时"; tags=@("个人成长","经验分享","心理学") },
    @{ title="从心理学角度看，真正值得深交的人"; cover="值得深交的人"; tags=@("个人成长","心理学","心理") },
    @{ title="人这一辈子，少数几个骗不了自己的真相"; cover="骗不了自己的真相"; tags=@("心理","个人成长","经验分享","运动") },
    @{ title="记录是改命的第一步"; cover="记录是改命第一步"; tags=@("个人成长","思维认知","心理学") },
    @{ title="单纯不是美德，是经历不够后的选择性"; cover="单纯不是美德"; tags=@("个人成长","心理","思维认知") },
    @{ title="为什么越聪明的人越喜欢看政治经济"; cover="聪明人看什么"; tags=@("个人成长","思维训练","认知") },
    @{ title="认知可以追求，通透可以追求，但别忘了脚下"; cover="别只追求通透"; tags=@("个人成长","思维","认知思维") },
    @{ title="慢下来，在今天是一种稀缺能力"; cover="慢下来是一种能力"; tags=@("个人成长","思维","心理学") },
    @{ title="看不见风浪，不是命好，是你还在浅水区"; cover="别停在浅水区"; tags=@("个人成长","情感共鸣","思维训练","心理学") },
    @{ title="真正能根除自卑的，只有一件事"; cover="根除自卑这件事"; tags=@("个人成长","每天学一点点","心理") },
    @{ title="真正改变社交层级的，不是讨好，而是松弛感"; cover="社交层级的关键"; tags=@("个人成长","思维认知","思维") },
    @{ title="在复杂时代活得简单，是一种智慧"; cover="活得简单的智慧"; tags=@("个人成长","思维","自我提升") },
    @{ title="在看不到结果的日子里，坚持做正确的事"; cover="坚持正确的事"; tags=@("个人成长","心理学","自我提升") },
    @{ title="人生中90%的亏，来自这4大陷阱"; cover="90%的亏来自哪里"; tags=@("个人成长","思维认知","自我提升") },
    @{ title="多出门真的能改命，别让房间成为人生边界"; cover="多出门真的改命"; tags=@("个人成长","自我提升","思维") },
    @{ title="30秒让陌生人对你产生信任感"; cover="30秒建立信任感"; tags=@("个人成长","思维","心理") }
)

function ConvertTo-SafeName {
    param([string]$Value)
    $invalid = [Regex]::Escape(([IO.Path]::GetInvalidFileNameChars() -join ""))
    $safe = [Regex]::Replace($Value, "[$invalid]", "")
    $safe = [Regex]::Replace($safe, "\s+", "")
    if ($safe.Length -gt 24) { $safe = $safe.Substring(0, 24) }
    return $safe
}

function Split-CoverLines {
    param([string]$Text)
    $chars = $Text.ToCharArray()
    $lines = New-Object System.Collections.Generic.List[string]
    $line = ""
    foreach ($char in $chars) {
        $line += $char
        if ($line.Length -ge 7) {
            $lines.Add($line)
            $line = ""
        }
    }
    if ($line.Length -gt 0) { $lines.Add($line) }
    return $lines.ToArray()
}

function New-Thumbnail {
    param(
        [string]$Path,
        [string]$Title,
        [string]$IndexText
    )

    $width = 1280
    $height = 720
    $bitmap = New-Object System.Drawing.Bitmap $width, $height
    $graphics = [System.Drawing.Graphics]::FromImage($bitmap)
    $graphics.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
    $graphics.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit

    $bg = New-Object System.Drawing.Drawing2D.LinearGradientBrush(
        (New-Object System.Drawing.Rectangle 0, 0, $width, $height),
        [System.Drawing.Color]::FromArgb(18, 26, 34),
        [System.Drawing.Color]::FromArgb(232, 185, 72),
        25
    )
    $graphics.FillRectangle($bg, 0, 0, $width, $height)

    $panelBrush = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(235, 255, 252, 240))
    $graphics.FillRectangle($panelBrush, 86, 90, 1108, 540)

    $accentBrush = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(26, 36, 46))
    $graphics.FillRectangle($accentBrush, 86, 90, 24, 540)

    $brandFont = New-Object System.Drawing.Font("Microsoft YaHei UI", 34, [System.Drawing.FontStyle]::Bold)
    $titleFont = New-Object System.Drawing.Font("Microsoft YaHei UI", 76, [System.Drawing.FontStyle]::Bold)
    $smallFont = New-Object System.Drawing.Font("Microsoft YaHei UI", 28, [System.Drawing.FontStyle]::Regular)

    $darkBrush = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(25, 32, 38))
    $mutedBrush = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(96, 92, 82))
    $goldBrush = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(190, 132, 32))

    $graphics.DrawString("派星星思维破局", $brandFont, $goldBrush, 150, 136)
    $graphics.DrawString($IndexText, $smallFont, $mutedBrush, 1010, 140)

    $lines = Split-CoverLines $Title
    $y = 250
    foreach ($line in $lines) {
        $graphics.DrawString($line, $titleFont, $darkBrush, 150, $y)
        $y += 96
    }
    $graphics.DrawString("个人成长 / 思维认知 / 心理洞察", $smallFont, $mutedBrush, 150, 560)

    $bitmap.Save($Path, [System.Drawing.Imaging.ImageFormat]::Jpeg)
    $graphics.Dispose()
    $bitmap.Dispose()
}

$files = Get-ChildItem -LiteralPath $SourceDir -Filter "*.mp4" -File | Sort-Object Name
if ($files.Count -ne $items.Count) {
    throw "视频数量 $($files.Count) 与预设元数据数量 $($items.Count) 不一致，请先检查。"
}

for ($i = 0; $i -lt $files.Count; $i++) {
    $number = "{0:D3}" -f ($i + 1)
    $item = $items[$i]
    $safeName = ConvertTo-SafeName $item.title
    $baseName = "$number`_$safeName"
    $videoName = "$baseName.mp4"
    $thumbName = "$baseName.jpg"
    $metadataName = "$baseName.json"

    $videoPath = Join-Path $videosDir $videoName
    Copy-Item -LiteralPath $files[$i].FullName -Destination $videoPath -Force
    $copied = Get-Item -LiteralPath $videoPath
    if ($copied.Length -ne $files[$i].Length) {
        throw "复制校验失败：$($files[$i].Name)"
    }
    # 当前桌面环境对删除原始下载文件返回拒绝访问；这里采用复制并校验。
    # NAS 上传队列只使用 data/pending 下的文件，原始下载目录可在确认无误后手动清理。
    New-Thumbnail -Path (Join-Path $thumbsDir $thumbName) -Title $item.cover -IndexText $number

    $description = @"
$($item.title)

这里是「派星星思维破局」：用更清醒的视角理解成长、关系、情绪和选择。

本期关键词：$($item.tags -join " / ")

#个人成长 #思维认知 #心理学
"@

    $metadata = [ordered]@{
        id = $baseName
        title = $item.title
        description = $description.Trim()
        tags = $item.tags
        categoryId = "22"
        privacyStatus = "private"
        madeForKids = $false
        video_file = $videoName
        thumbnail_file = $thumbName
        source_file = $files[$i].Name
    }

    $json = $metadata | ConvertTo-Json -Depth 5
    Set-Content -LiteralPath (Join-Path $metadataDir $metadataName) -Value $json -Encoding UTF8
}

Write-Host "整理完成：$($files.Count) 个视频已复制到 $pendingDir"



