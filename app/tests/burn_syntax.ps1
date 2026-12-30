# Checks burn.ps1 without Windows: its grammar, and its C# with the old compiler level Windows has (C# 5).
$ErrorActionPreference = 'Stop'
$path = Join-Path $PSScriptRoot '../burn.ps1'
$errors = $null; $tokens = $null
[void][System.Management.Automation.Language.Parser]::ParseFile($path, [ref]$tokens, [ref]$errors)
if ($errors) { $errors; exit 1 }
$source = [regex]::Match((Get-Content $path -Raw), "(?s)@'\r?\n(.*?)\r?\n'@").Groups[1].Value
Add-Type -TypeDefinition $source -CompilerOptions '-langversion:5'
$tmp = New-TemporaryFile
[IO.File]::WriteAllBytes($tmp, [byte[]](0..255) * 80)
$s = New-Object ImageStream "$tmp"
$n = [Runtime.InteropServices.Marshal]::AllocHGlobal(8)
$all = New-Object System.Collections.Generic.List[byte]
do { $b = New-Object byte[] 2048; $s.Read($b, 2048, $n); $got = [Runtime.InteropServices.Marshal]::ReadInt32($n); if ($got) { $all.AddRange([byte[]]$b[0..($got - 1)]) } } while ($got)
if (Compare-Object $all.ToArray() ([IO.File]::ReadAllBytes($tmp)) -SyncWindow 0) { 'different bytes'; exit 1 }
$s.Seek(100, 0, $n); if ([Runtime.InteropServices.Marshal]::ReadInt64($n) -ne 100) { 'seek'; exit 1 }
$st = New-Object System.Runtime.InteropServices.ComTypes.STATSTG
$s.Stat([ref]$st, 0); if ($st.cbSize -ne 20480) { 'stat'; exit 1 }
$s.Close(); Remove-Item $tmp
'PASS burn.ps1'
