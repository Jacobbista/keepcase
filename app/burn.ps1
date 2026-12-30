# Blu-ray drives on Windows, through Windows' own burning service (IMAPI2).
#   burn.ps1 -Do list                        one JSON line for each optical drive
#   burn.ps1 -Do burn -Drive E -Iso x.iso    "PROGRESS <written> <all>" lines, then "DONE"
#   burn.ps1 -Do folders                     the folders open in Explorer
param([string]$Do, [string]$Drive, [string]$Iso)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)

function Fail($code, $detail) {
    [Console]::Out.WriteLine('ERROR ' + $code + ' ' + ("$detail" -replace '\s+', ' '))
    exit 1
}

function Recorders {
    $master = New-Object -ComObject IMAPI2.MsftDiscMaster2
    for ($i = 0; $i -lt $master.Count; $i++) {
        $r = New-Object -ComObject IMAPI2.MsftDiscRecorder2
        $r.InitializeDiscRecorder($master.Item($i))
        $r
    }
}

if ($Do -eq 'folders') {
    foreach ($w in (New-Object -ComObject Shell.Application).Windows()) {
        try { [Console]::Out.WriteLine('FOLDER ' + $w.Document.Folder.Self.Path) } catch { }
    }
    exit 0
}

if ($Do -eq 'list') {
    foreach ($r in Recorders) {
        $letter = "$(@($r.VolumePathNames)[0])".TrimEnd('\').TrimEnd(':')
        $d = @{ letter = $letter; name = ("$($r.VendorId) $($r.ProductId)" -replace '\s+', ' ').Trim(); media = 0; free = 0; blank = $false; ok = $false }
        try {
            $f = New-Object -ComObject IMAPI2.MsftDiscFormat2Data
            # profiles of the drive: 0x41 and 0x43 are written BD-R and BD-RE
            $d.bluray = [bool](@($r.SupportedProfiles) | Where-Object { $_ -eq 0x41 -or $_ -eq 0x42 -or $_ -eq 0x43 })
            if ($f.IsCurrentMediaSupported($r)) {
                $f.Recorder = $r
                $f.ClientName = 'Keepcase'
                $d.media = [int]$f.CurrentPhysicalMediaType
                $d.blank = [bool]$f.MediaHeuristicallyBlank
                $d.total = [long]$f.TotalSectorsOnMedia
                $d.free = [long]$f.FreeSectorsOnMedia
                # sectors a second; the fastest is the one Windows burns with
                try { $d.speed = [int](@($f.SupportedWriteSpeeds) | Measure-Object -Maximum).Maximum } catch { }
                $d.ok = $true
                # what a rewritable disc holds now, to say what will be erased
                if ($d.media -eq 0x13 -and $letter) {
                    try {
                        $v = New-Object System.IO.DriveInfo $letter
                        if ($v.IsReady) { $d.label = "$($v.VolumeLabel)"; $d.held = [long]($v.TotalSize - $v.TotalFreeSpace) }
                    } catch { }
                }
            }
        } catch { $d.problem = "$($_.Exception.Message)" }
        [Console]::Out.WriteLine('DRIVE ' + (ConvertTo-Json $d -Compress))
    }
    exit 0
}

if ($Do -ne 'burn') { Fail 'usage' $Do }

Add-Type -TypeDefinition @'
using System;
using System.IO;
using System.Runtime.InteropServices;
using System.Runtime.InteropServices.ComTypes;

// The image as the stream Windows burns from; says how much of it was taken.
[ComVisible(true), ClassInterface(ClassInterfaceType.None)]
public class ImageStream : IStream
{
    readonly FileStream file;
    long told;
    public ImageStream(string path)
    {
        file = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.Read, 1 << 20);
    }
    public void Read(byte[] pv, int cb, IntPtr pcbRead)
    {
        int got = 0;
        while (got < cb)
        {
            int n = file.Read(pv, got, cb - got);
            if (n <= 0) break;
            got += n;
        }
        if (pcbRead != IntPtr.Zero) Marshal.WriteInt32(pcbRead, got);
        if (file.Position - told >= 16000000 || file.Position == file.Length)
        {
            told = file.Position;
            Console.Out.WriteLine("PROGRESS " + told + " " + file.Length);
            Console.Out.Flush();
        }
    }
    public void Seek(long move, int origin, IntPtr newPosition)
    {
        long at = file.Seek(move, (SeekOrigin)origin);
        if (newPosition != IntPtr.Zero) Marshal.WriteInt64(newPosition, at);
    }
    public void Stat(out System.Runtime.InteropServices.ComTypes.STATSTG s, int flag)
    {
        s = new System.Runtime.InteropServices.ComTypes.STATSTG();
        s.type = 2;
        s.cbSize = file.Length;
        s.grfMode = 0;
    }
    public void Write(byte[] pv, int cb, IntPtr written) { throw new NotSupportedException(); }
    public void SetSize(long size) { throw new NotSupportedException(); }
    public void CopyTo(IStream to, long cb, IntPtr read, IntPtr written) { throw new NotSupportedException(); }
    public void Commit(int flags) { }
    public void Revert() { throw new NotSupportedException(); }
    public void LockRegion(long offset, long cb, int type) { throw new NotSupportedException(); }
    public void UnlockRegion(long offset, long cb, int type) { throw new NotSupportedException(); }
    public void Clone(out IStream copy) { copy = null; throw new NotSupportedException(); }
    public void Close() { file.Close(); }
}
'@

$recorder = $null
foreach ($r in Recorders) {
    if ("$(@($r.VolumePathNames)[0])".TrimEnd('\').TrimEnd(':') -eq $Drive) { $recorder = $r }
}
if (-not $recorder) { Fail 'no_drive' $Drive }
$stream = $null
try {
    $format = New-Object -ComObject IMAPI2.MsftDiscFormat2Data
    if (-not $format.IsCurrentMediaSupported($recorder)) { Fail 'no_disc' }
    $format.Recorder = $recorder
    $format.ClientName = 'Keepcase'
    $kind = [int]$format.CurrentPhysicalMediaType
    if ($kind -ne 0x12 -and $kind -ne 0x13) { Fail 'not_bluray' $kind }
    if ($kind -eq 0x13) { $format.ForceOverwrite = $true }
    elseif (-not $format.MediaHeuristicallyBlank) { Fail 'not_blank' }
    else { $format.ForceMediaToBeClosed = $true }
    $sectors = [long]((Get-Item -LiteralPath $Iso).Length / 2048)
    $room = if ($kind -eq 0x13) { [long]$format.TotalSectorsOnMedia } else { [long]$format.FreeSectorsOnMedia }
    if ($sectors -gt $room) { Fail 'too_big' }
    $stream = New-Object ImageStream $Iso
    [Console]::Out.WriteLine('START')
    $format.Write($stream)
    [Console]::Out.WriteLine('DONE')
} catch {
    Fail 'burn' $_.Exception.Message
} finally {
    if ($stream) { $stream.Close() }
}
