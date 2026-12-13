# Prepare a fresh Win64 Development archive when only Content has changed.
# The reference is a previously tested build with Project/windows, Visit
# and manifest-Visit.csv. This command never runs UAT on the original.
# Run -CheckOnly before the actual cook. Publish only after testing Visit.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$Reference,
    [Parameter(Mandatory)][ValidatePattern('^[0-9]{8}-[0-9]{4}-[A-Za-z0-9_-]+$')][string]$Edition,
    [Parameter(Mandatory)][string]$Guide,
    [string]$Project = (Split-Path -Parent $PSScriptRoot),
    [string]$Engine = 'C:\Program Files\Epic Games\UE_5.8\Engine',
    [switch]$CheckOnly
)
$ErrorActionPreference = 'Stop'
$clock = [Diagnostics.Stopwatch]::StartNew()
$root = "D:\MuseeVision-Builds\$Edition"
$old = Join-Path (Resolve-Path -LiteralPath $Reference).Path 'Project\windows'
$live = (Resolve-Path -LiteralPath $Project).Path
$projectName = 'MuseeVision.uproject'
$game = 'Binaries\Win64\MuseeVision.exe'
$manifestName = 'MuseeVision\' + $game
$guideFile = (Get-Item -LiteralPath $Guide).FullName
$stage = Join-Path $root 'Project\windows'
$driveC = (Get-PSDrive -Name C).Free
$driveD = (Get-PSDrive -Name D).Free
"Free GiB on C {0:N1}, D {1:N1}" -f ($driveC/1GB), ($driveD/1GB)
if ($driveC -lt 40GB -or $driveD -lt 100GB) { throw 'Insufficient space for the development cook' }
if (Test-Path -LiteralPath $root) { throw "An archive already exists at $root" }
if (!(Test-Path -LiteralPath "$Engine\Build\BatchFiles\RunUAT.bat")) { throw 'Check the Unreal installation' }
if ((Get-Item -LiteralPath $guideFile).Length -lt 1000) { throw 'Missing field guide' }

function Assert-PreviewFileMatch([string]$First, [string]$Second) {
    if ((Get-FileHash -LiteralPath $First).Hash -ne (Get-FileHash -LiteralPath $Second).Hash) {
        throw "A full build is required. Changed input $Second"
    }
}

function Get-PreviewInputs([string]$Path) {
    foreach ($section in 'Config','Source','Plugins') {
        Get-ChildItem -LiteralPath (Join-Path $Path $section) -Recurse -File -Force | ForEach-Object {
            $rel = $_.FullName.Substring($Path.Length + 1)
            if ($rel -match '\\(Intermediate|Saved)\\') { return }
            # Use the complete previous toolchain, including editor modules.
            # Compiled editor symbols include the previous build directory.
            if ($rel -match '^Plugins\\.*\\Binaries\\Win64\\UnrealEditor-[^\\]+\.(dll|pdb)$') { return }
            if ($_.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw "Unexpected link $rel" }
            $rel
        }
    }
}

$current = @(Get-PreviewInputs $live)
$previous = @(Get-PreviewInputs $old)
if ($current.Count -eq 0 -or (Compare-Object -ReferenceObject $current -DifferenceObject $previous)) {
    throw 'The code, configuration or plugin inventory has changed. Make a full build.'
}
foreach ($name in ($current + $projectName)) {
    Assert-PreviewFileMatch (Join-Path $old $name) (Join-Path $live $name)
}
$repo = Split-Path -Parent $live
foreach ($name in 'data\artworks.json','data\sculptures.json','data\classical.json',
                  'data\albion.json','assets\collection.json','assets\sky\stars.bin') {
    Assert-PreviewFileMatch (Join-Path $repo $name) (Join-Path "$live\Content\MuseeData" $name)
}
$build = Get-Content -LiteralPath "$Engine\Build\Build.version" -Raw | ConvertFrom-Json
foreach ($name in 'MuseeVision','MuseeVisionEditor') {
    $receipt = Get-Content -LiteralPath "$old\Binaries\Win64\$name.target" -Raw | ConvertFrom-Json
    if ($receipt.TargetName -ne $name -or $receipt.Configuration -ne 'Development' -or
        $receipt.Platform -ne 'Win64' -or [int]$build.Changelist -le 0) { throw 'Unrecognized build receipt' }
    foreach ($field in 'MajorVersion','MinorVersion','PatchVersion','Changelist','BranchName') {
        if ($build.$field -ne $receipt.Version.$field) { throw "Unreal changed at $field" }
    }
}
$checks = @(Import-Csv -LiteralPath "$Reference\manifest-Visit.csv" | Where-Object File -eq $manifestName)
if ($checks.Count -ne 1 -or (Get-FileHash -LiteralPath "$old\$game").Hash -ne $checks[0].Sha256) {
    throw 'The reference executable differs from the tested application'
}
Assert-PreviewFileMatch "$old\$game" "$Reference\Visit\$manifestName"
$verified = $clock.Elapsed.TotalSeconds
"Verified $($current.Count) code, config and plugin files and the tested binary in {0:N2} s" -f $verified
if ($CheckOnly) { return }

$null = New-Item -ItemType Directory -Path $root
$null = New-Item -ItemType Directory -Path $stage
$null = New-Item -ItemType Directory -Path "$root\Temp"
foreach ($name in 'Config','Source','Plugins','Binaries','Content') {
    $inputRoot = if ($name -eq 'Content') { $live } else { $old }
    $from = Join-Path $inputRoot $name
    $to = Join-Path $stage $name
    # The archive is independent of subsequent edits in the worktree.
    if ($name -eq 'Plugins') {
        & robocopy.exe $from $to /E /XJ /XD Intermediate Saved /COPY:DAT /DCOPY:DAT /MT:6 /R:1 /W:1 /NFL /NDL /NJH /NP "/LOG:$root\copy-$name.log" | Out-Null
    } else {
        & robocopy.exe $from $to /E /XJ /COPY:DAT /DCOPY:DAT /MT:6 /R:1 /W:1 /NFL /NDL /NJH /NP "/LOG:$root\copy-$name.log" | Out-Null
    }
    if ($LASTEXITCODE -ge 8) { throw "Failed copying $name" }
}
Copy-Item -LiteralPath "$old\$projectName" -Destination $stage
Copy-Item -LiteralPath $guideFile -Destination "$root\Project\Chenghuai-Materials.html"
Assert-PreviewFileMatch "$old\$game" "$stage\$game"
$copied = $clock.Elapsed.TotalSeconds
$priorTemp = $env:TEMP
$priorTmp = $env:TMP
$log = Join-Path $root 'cook.log'
try {
    $env:TEMP = "$root\Temp"
    $env:TMP = $env:TEMP
    $cook = @('BuildCookRun',"-project=$stage\$projectName",'-noP4','-utf8output','-unattended',
              '-target=MuseeVision','-platform=Win64','-clientconfig=Development',
              '-skipbuild','-nocompileeditor','-cook','-stage','-pak','-iostore','-prereqs',
              '-nodebuginfo','-archive',"-archivedirectory=$root\Archive",
              '-AdditionalCookerOptions=-nullrhi -CoreLimit=6')
    & "$Engine\Build\BatchFiles\RunUAT.bat" @cook > $log 2>&1
    if ($LASTEXITCODE -ne 0) { throw "Cook failed. Review $log" }
} finally {
    $env:TEMP = $priorTemp
    $env:TMP = $priorTmp
}
Assert-PreviewFileMatch "$old\$game" "$root\Archive\Windows\$manifestName"
"Snapshot {0:N2} s, cook and package {1:N2} s, total {2:N2} s" -f ($copied-$verified),($clock.Elapsed.TotalSeconds-$copied),$clock.Elapsed.TotalSeconds
Get-Content -LiteralPath $log -Tail 8
