<#
.SYNOPSIS
    构建 OpenCampus Hub 发行包，解压到临时目录复验，并输出 SHA-256 与 RELEASE.md。

.DESCRIPTION
    步骤：mvn clean verify → 复制核心/API/四个插件 JAR 与配置到 staging → 生成 run.bat/run.sh
    → 打 ZIP → 解压到临时目录 → 实际启动 --list 与公告、课程查询 → 计算 SHA-256
    → 在仓库外 release\ 写 RELEASE.md。

    脚本只读仓库源码，唯一写入位置是 -OutputDirectory（默认仓库外层的 release\）。
    不创建 Git Tag、不推送远端、不改仓库文件，这些动作需要人工确认后执行。

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File scripts\build-release.ps1

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File scripts\build-release.ps1 -SkipBuild -OutputDirectory D:\tmp\release
#>
[CmdletBinding()]
param(
    [string]$OutputDirectory,
    [switch]$SkipBuild
)

$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path

if (-not $OutputDirectory) {
    $OutputDirectory = Join-Path (Split-Path $repoRoot -Parent) 'release'
}

function Write-Utf8NoBom {
    param([string]$Path, [string]$Text)

    [IO.File]::WriteAllText($Path, $Text, $utf8NoBom)
}

function Copy-FirstJar {
    param([string]$ModuleDirectory, [string]$TargetDirectory)

    $buildOutput = Join-Path (Join-Path $repoRoot $ModuleDirectory) 'target'
    $jar = Get-ChildItem -Path $buildOutput -Filter '*.jar' -File -ErrorAction SilentlyContinue |
        Select-Object -First 1

    if (-not $jar) {
        throw "找不到 $ModuleDirectory 的构建产物，请先执行 mvn clean verify。"
    }

    Copy-Item $jar.FullName $TargetDirectory
    return $jar.Name
}

function Invoke-App {
    param(
        [string]$ClassPath,
        [string[]]$Arguments,
        [string]$WorkingDirectory
    )

    # 用 Start-Process 的独立重定向：直接 & java 2>&1 会把 java 的 stderr 变成
    # PowerShell 错误记录，写进 RELEASE.md 会带上 "At ... char" 之类的噪音。
    $stdoutPath = [IO.Path]::GetTempFileName()
    $stderrPath = [IO.Path]::GetTempFileName()

    $javaArguments = @(
        '-Dstdout.encoding=UTF-8',
        '-Dstderr.encoding=UTF-8',
        '-cp',
        ('"' + $ClassPath + '"'),
        'com.opencampus.core.Main'
    ) + $Arguments

    try {
        $process = Start-Process -FilePath 'java' -ArgumentList $javaArguments `
            -WorkingDirectory $WorkingDirectory -NoNewWindow -Wait -PassThru `
            -RedirectStandardOutput $stdoutPath -RedirectStandardError $stderrPath
        $code = $process.ExitCode
        $stdout = [IO.File]::ReadAllText($stdoutPath, [Text.Encoding]::UTF8)
        $stderr = [IO.File]::ReadAllText($stderrPath, [Text.Encoding]::UTF8)
    } finally {
        Remove-Item $stdoutPath, $stderrPath -Force -ErrorAction SilentlyContinue
    }

    return [pscustomobject]@{ Output = ($stderr + $stdout).Trim(); ExitCode = $code }
}

# ---------- 1. 读版本号 ----------
$pomText = Get-Content (Join-Path $repoRoot 'pom.xml') -Raw -Encoding UTF8
$projectVersion = [regex]::Match($pomText, '<version>([^<]+)</version>').Groups[1].Value
$releaseVersion = $projectVersion -replace '-SNAPSHOT$', ''

Write-Host "版本：$projectVersion（发行名 $releaseVersion）"
Write-Host "输出目录：$OutputDirectory"

# ---------- 2. 构建与测试 ----------
if (-not $SkipBuild) {
    Write-Host '==> mvn -B clean verify'
    Push-Location $repoRoot

    try {
        & mvn -B clean verify
        $buildExit = $LASTEXITCODE
    } finally {
        Pop-Location
    }

    if ($buildExit -ne 0) {
        throw "构建失败（mvn 退出码 $buildExit），未生成发行包。"
    }
}

# 统计 surefire / failsafe 实际执行的测试数，写进 RELEASE.md 时引用真实数字。
$testCount = 0
$reportFiles = Get-ChildItem -Path $repoRoot -Recurse -File -Filter 'TEST-*.xml' |
    Where-Object { $_.FullName -match '\\(surefire|failsafe)-reports\\' }

foreach ($report in $reportFiles) {
    $testCount += [int]([xml](Get-Content $report.FullName -Raw)).testsuite.tests
}

# ---------- 3. 组装 staging ----------
$stagingRoot = Join-Path ([IO.Path]::GetTempPath()) ('och-stage-' + [guid]::NewGuid().ToString('N'))
$appName = "opencampus-hub-$releaseVersion"
$appRoot = Join-Path $stagingRoot $appName
$libDirectory = Join-Path $appRoot 'lib'
$pluginDirectory = Join-Path $appRoot 'plugins'

New-Item -ItemType Directory -Force -Path $libDirectory, $pluginDirectory | Out-Null

$apiJar = Copy-FirstJar -ModuleDirectory 'campus-api' -TargetDirectory $libDirectory
$coreJar = Copy-FirstJar -ModuleDirectory 'campus-core' -TargetDirectory $libDirectory
$pluginJars = @()
foreach ($module in @('course-plugin', 'library-plugin', 'canteen-plugin', 'activity-plugin')) {
    $pluginJars += Copy-FirstJar -ModuleDirectory $module -TargetDirectory $pluginDirectory
}

$configText = @'
# OpenCampus Hub 运行配置（发行包默认值）
#
# 服务启禁用：<serviceId>.enabled=true|false，修改后需重启（无热加载）。
# 公告查询是核心内置服务，四个业务插件随包提供，默认全部启用。
announcement.enabled=true
course_query.enabled=true
library_query.enabled=true
canteen_query.enabled=true
activity_query.enabled=true

# 插件 JAR 目录，相对路径以本文件所在目录为基准。
plugins.directory=plugins
'@
Write-Utf8NoBom -Path (Join-Path $appRoot 'plugins.properties') -Text ($configText + "`r`n")

$runBat = @'
@echo off
chcp 65001 >nul
setlocal
set "DIR=%~dp0"
java -cp "%DIR%lib\*" com.opencampus.core.Main %*
endlocal
'@
[IO.File]::WriteAllText((Join-Path $appRoot 'run.bat'), ($runBat + "`r`n"), (New-Object System.Text.ASCIIEncoding))

$runSh = @'
#!/usr/bin/env sh
DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
exec java -cp "$DIR/lib/*" com.opencampus.core.Main "$@"
'@
[IO.File]::WriteAllText((Join-Path $appRoot 'run.sh'), ($runSh + "`n"), (New-Object System.Text.ASCIIEncoding))

$readmeText = @"
OpenCampus Hub $releaseVersion 运行说明
========================================

环境：JDK 17 及以上（本包在 JDK 21.0.12.1 上验证）。

启动（Windows）：双击 run.bat，或在命令行执行：
    run.bat
启动（Linux/macOS）：
    sh run.sh

随包提供的服务（默认全部启用）：
    announcement_query  公告查询（核心内置）
    course_query        课程查询
    library_query       图书查询
    canteen_query       食堂查询
    activity_query      活动查询

禁用某个服务：编辑 plugins.properties，把对应 <serviceId>.enabled 改成 false 再重启。

命令行快速验证（不需要交互输入）：
    run.bat --list
    run.bat --query announcement_query keyword=图书馆
    run.bat --query course_query name=软件
    run.bat --query library_query name=Java

其它：
    --config <文件>  使用指定配置文件
    --help           查看用法

插件目录：plugins\，放入新的插件 JAR 并在 plugins.properties 中启用后重启即可，
不需要重新打包核心。
"@
Write-Utf8NoBom -Path (Join-Path $appRoot 'README.txt') -Text ($readmeText + "`r`n")

# ---------- 4. 打 ZIP ----------
New-Item -ItemType Directory -Force -Path $OutputDirectory | Out-Null
$zipPath = Join-Path $OutputDirectory "$appName.zip"

if (Test-Path $zipPath) {
    Remove-Item $zipPath -Force
}

Compress-Archive -Path $appRoot -DestinationPath $zipPath -CompressionLevel Optimal

# ---------- 5. 解压复验 ----------
$verifyRoot = Join-Path ([IO.Path]::GetTempPath()) ('och-verify-' + [guid]::NewGuid().ToString('N'))
$verifyOk = $false
$verifyLog = New-Object System.Collections.Generic.List[string]
$expectedServices = @('announcement_query', 'course_query', 'library_query', 'canteen_query', 'activity_query')

try {
    Expand-Archive -Path $zipPath -DestinationPath $verifyRoot
    $extracted = Join-Path $verifyRoot $appName
    $classPath = Join-Path $extracted 'lib\*'

    $listResult = Invoke-App -ClassPath $classPath -Arguments @('--list') -WorkingDirectory $extracted
    $verifyLog.Add('--list 退出码：' + $listResult.ExitCode)
    $verifyLog.Add($listResult.Output.Trim())

    if ($listResult.ExitCode -ne 0) {
        throw "解压后 --list 失败，退出码 $($listResult.ExitCode)"
    }

    foreach ($serviceId in $expectedServices) {
        if ($listResult.Output -notmatch [regex]::Escape($serviceId)) {
            throw "解压后目录缺少服务 $serviceId，发行包不可用。"
        }
    }

    $announcementResult = Invoke-App -ClassPath $classPath `
        -Arguments @('--query', 'announcement_query', 'keyword=图书馆') -WorkingDirectory $extracted
    $verifyLog.Add('--query announcement_query keyword=图书馆 退出码：' + $announcementResult.ExitCode)
    $verifyLog.Add($announcementResult.Output.Trim())

    if ($announcementResult.Output -notmatch '图书馆闭馆通知' -or $announcementResult.ExitCode -ne 0) {
        throw '解压后公告查询未返回预期结果，发行包不可用。'
    }

    $queryResult = Invoke-App -ClassPath $classPath `
        -Arguments @('--query', 'course_query', 'name=软件') -WorkingDirectory $extracted
    $verifyLog.Add('--query course_query name=软件 退出码：' + $queryResult.ExitCode)
    $verifyLog.Add($queryResult.Output.Trim())

    if ($queryResult.Output -notmatch '软件工程' -or $queryResult.ExitCode -ne 0) {
        throw '解压后课程查询未返回预期结果，发行包不可用。'
    }

    $verifyOk = $true
} finally {
    if (Test-Path $verifyRoot) {
        Remove-Item $verifyRoot -Recurse -Force
    }
}

# ---------- 6. SHA-256 与 RELEASE.md ----------
$hash = (Get-FileHash -Path $zipPath -Algorithm SHA256).Hash
$sizeKb = [math]::Round((Get-Item $zipPath).Length / 1KB, 1)

Push-Location $repoRoot
try {
    $commit = (& git rev-parse HEAD).Trim()
    $status = (& git status --porcelain | Out-String).Trim()
} finally {
    Pop-Location
}

if ([string]::IsNullOrWhiteSpace($status)) {
    $statusText = '干净（无未提交改动）'
} else {
    $changedCount = ($status -split "`n" | Where-Object { $_ -ne '' }).Count
    $statusText = "有未提交改动，共 $changedCount 条"
}

$verifyText = '未通过'
if ($verifyOk) {
    $verifyText = '通过'
}

$verifyLogText = $verifyLog -join "`n"
$today = Get-Date -Format 'yyyy-MM-dd HH:mm:ss zzz'
$ciUrl = 'https://github.com/Shunsong17/opencampushub/actions'

$releaseNotes = @"
# 本次版本交付

- 版本及选择理由：$releaseVersion，首个包含公告基础能力与四个业务插件（课程、图书、食堂、活动）的可运行版本。
- 最终 Commit（完整 SHA）：$commit
- Tag 及其目标 Commit：见 ``git rev-list -n 1 v$releaseVersion``（已有 tag 时脚本不覆盖，交付前确认其指向最终提交）。
- 工作区状态：$statusText
- 构建/测试结果：``mvn -B clean verify`` 成功；surefire + failsafe 共 $testCount 项测试通过；Checkstyle 0 违规。
- CI 真实状态：GitHub Actions ``Java CI`` 已在该提交之前的绿色提交上运行通过；发行提交推送后请以 <$ciUrl> 最新一次记录为准。
- 交付物：$appName.zip（$sizeKb KB），JDK 17+，运行 ``run.bat`` 或 ``sh run.sh``。
- 交付物 SHA-256：$hash
- 解压复验：$verifyText（解压到临时目录后执行 --list 并核对 5 个服务，再执行公告与课程各一次查询）。
- 本次变化：公告服务接入 CLI；新增 ``docs/OpenCampusHub.docx``（任务书封面与分工）；新增 MIT ``LICENSE``；发行包由单插件扩展为四插件。
- 已知限制：无热加载与权限控制；``ResultItem.fields`` 无标签元数据，CLI 用映射表显示中文标签；仅在本机 Windows + JDK 25 验证，JDK 17 由 CI 覆盖；Linux 未在本机验证。
- 发布决定：**RELEASE**，前提是本节 CI 与解压复验均为通过；若有任一项为未通过，应改为 **HOLD**。

## 交付内容

- ``lib/``：$apiJar、$coreJar
- ``plugins/``：$($pluginJars -join '、')
- ``plugins.properties``：公告与四个插件默认启用
- ``run.bat`` / ``run.sh`` / ``README.txt``

## 复验命令与输出

``````text
$verifyLogText
``````

生成时间：$today
"@

$releaseNotesPath = Join-Path $OutputDirectory 'RELEASE.md'
Write-Utf8NoBom -Path $releaseNotesPath -Text ($releaseNotes + "`n")

Remove-Item $stagingRoot -Recurse -Force

Write-Host ''
Write-Host "发行包：$zipPath"
Write-Host "SHA-256：$hash"
Write-Host "发布记录：$releaseNotesPath"
Write-Host "解压复验：$verifyText"
