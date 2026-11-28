param(
    [string[]]$Repos = @('C:\Projects\Altium\PMU', 'C:\Projects\Altium\PCM', 'C:\Projects\Altium\xIM')
)
# Extracts a few real PcbDoc revisions (LFS-resolved) into bench\corpus. The folder is git-ignored: these are private designs.
$out = Join-Path $PSScriptRoot 'corpus'
New-Item -ItemType Directory -Force $out | Out-Null
foreach ($repo in $Repos) {
    if (-not (Test-Path $repo)) { continue }
    Push-Location $repo
    $name = Split-Path $repo -Leaf
    $files = git ls-files '*.PcbDoc'
    foreach ($f in $files) {
        $stem = [IO.Path]::GetFileNameWithoutExtension($f) -replace '\s+', '_'
        $target = Join-Path $out "$name-$stem.PcbDoc"
        # `cat-file --filters` runs the LFS smudge filter, so this is the real document, not a pointer
        cmd /c "git cat-file --filters `"HEAD:$f`" > `"$target`""
        $len = (Get-Item $target).Length
        if ($len -lt 2000) { Remove-Item $target; continue }
        "{0,8:N1} MB  {1}" -f ($len / 1MB), $target
    }
    Pop-Location
}
