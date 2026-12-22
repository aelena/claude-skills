# Build one marketplace zip per skill into dist\.
#
#   .\package.ps1                      # every skill
#   .\package.ps1 llms-txt memoria     # a subset
#
# Each zip holds a single top-level folder named after the skill, with SKILL.md
# at its root, text files only, and forward-slash entry names. Local permission
# files (.claude\), .gitignore and OS junk are left out. The script refuses to
# package a skill whose frontmatter name does not match its folder, or that
# contains a file that is not plain text.

param([string[]]$Skills)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem

$RepoDir = $PSScriptRoot
$DistDir = Join-Path $RepoDir 'dist'
$ExcludeDirs = @('.claude', '.git', 'node_modules', '__pycache__')
$ExcludeFiles = @('.gitignore', '.gitattributes', '.DS_Store', 'Thumbs.db')
$TextExtensions = @('.md', '.sh', '.py', '.json', '.txt', '.yaml', '.yml', '.ps1', '.cmd', '.css', '.js', '.html', '')

if (-not $Skills) {
    $Skills = Get-ChildItem -Directory $RepoDir |
        Where-Object { $_.Name -ne 'graft' -and (Test-Path (Join-Path $_.FullName 'SKILL.md')) } |
        Select-Object -ExpandProperty Name |
        Sort-Object
}

New-Item -ItemType Directory -Force -Path $DistDir | Out-Null
$failed = $false

foreach ($skill in $Skills) {
    $src = Join-Path $RepoDir $skill
    $skillMd = Join-Path $src 'SKILL.md'
    if (-not (Test-Path $skillMd)) { Write-Warning "skip   $skill (no SKILL.md)"; $failed = $true; continue }

    # Frontmatter checks: opens with ---, has name matching the folder, has a description.
    $lines = Get-Content $skillMd
    $end = [Array]::IndexOf($lines, '---', 1)
    if ($lines[0] -ne '---' -or $end -lt 2) { Write-Warning "skip   $skill (no frontmatter)"; $failed = $true; continue }
    $front = $lines[1..($end - 1)]
    $name = ($front | Where-Object { $_ -match '^name:\s*(.+)$' } | ForEach-Object { $Matches[1].Trim() }) | Select-Object -First 1
    $desc = ($front | Where-Object { $_ -match '^description:\s*(.+)$' } | ForEach-Object { $Matches[1].Trim() }) | Select-Object -First 1
    if ($name -ne $skill) { Write-Warning "skip   $skill (frontmatter name '$name' does not match the folder)"; $failed = $true; continue }
    if (-not $desc) { Write-Warning "skip   $skill (no description)"; $failed = $true; continue }
    if ($desc.Length -gt 1024) { Write-Warning "skip   $skill (description is $($desc.Length) characters; the limit is 1024)"; $failed = $true; continue }
    if ($desc -match ':\s' -and $desc -notmatch '^["''>|]') { Write-Warning "skip   $skill (unquoted description contains ': ', which is invalid YAML)"; $failed = $true; continue }

    $files = Get-ChildItem -Path $src -Recurse -File -Force | Where-Object {
        $rel = $_.FullName.Substring($src.Length + 1)
        $parts = $rel -split '[\\/]'
        -not ($parts | Where-Object { $ExcludeDirs -contains $_ }) -and ($ExcludeFiles -notcontains $_.Name)
    }

    $bad = $files | Where-Object { $TextExtensions -notcontains $_.Extension.ToLower() }
    if ($bad) { Write-Warning "skip   $skill (not plain text: $($bad.Name -join ', '))"; $failed = $true; continue }

    $zipPath = Join-Path $DistDir "$skill.zip"
    if (Test-Path $zipPath) { Remove-Item -Force $zipPath }
    $zip = [System.IO.Compression.ZipFile]::Open($zipPath, 'Create')
    try {
        foreach ($f in $files) {
            $rel = $f.FullName.Substring($src.Length + 1) -replace '\\', '/'
            [System.IO.Compression.ZipFileExtensions]::CreateEntryFromFile($zip, $f.FullName, "$skill/$rel") | Out-Null
        }
    } finally { $zip.Dispose() }

    $kb = [math]::Round((Get-Item $zipPath).Length / 1KB, 1)
    Write-Output ("zip    {0,-14} {1,3} files  {2,6} KB  description {3} chars" -f $skill, $files.Count, $kb, $desc.Length)
}

Write-Output ""
Write-Output "Zips are in $DistDir."
if ($failed) { exit 1 }
